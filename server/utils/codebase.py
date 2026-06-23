import hashlib
import os
import tempfile
from pathlib import Path

SKIP_DIRS = {"node_modules", "dist", ".git", "__pycache__", ".next", "build", "coverage"}
INCLUDE_EXTENSIONS = {
    ".ts", ".tsx", ".js", ".jsx", ".css", ".json", ".md",
    ".py", ".prisma", ".sql", ".yaml", ".yml", ".toml", ".graphql",
}
MAX_FILE_CHARS = 50_000
CONTEXT_KEY_PREFIX = "bifrost-ctx://"
TASK_BUDGET_CHARS = 40_000    # ~10k tokens — used when task is provided
FULL_BUDGET_CHARS = 400_000   # fallback when no task

_STOPWORDS = {
    "a", "an", "the", "and", "or", "in", "to", "for", "of", "with",
    "build", "create", "add", "make", "implement", "generate", "write",
    "new", "update", "fix", "that", "this", "from", "into", "it", "is",
    "component", "page", "screen", "feature", "function", "file",
}


def _task_words(task: str) -> set[str]:
    return {
        w.strip(".,()[]{}:;\"'")
        for w in task.lower().split()
        if len(w) > 2 and w.strip(".,()[]{}:;\"'") not in _STOPWORDS
    }


def _score_file(path: Path, preview: str, task_words: set[str]) -> float:
    """Higher = more relevant. Filename stem matches weighted 5×."""
    name = path.stem.lower()
    name_score = sum(w in name for w in task_words) * 5
    content_score = sum(preview.count(w) for w in task_words)
    return name_score + content_score


def _stable_cache_path(project_path: str, task: str, newest_mtime: float) -> Path:
    """Deterministic cache file per (project, task, freshness). Same inputs = instant re-read."""
    key = hashlib.md5(f"{project_path}:{task}:{newest_mtime:.3f}".encode()).hexdigest()
    return Path(tempfile.gettempdir()) / f"bifrost_ctx_{key}.txt"


def write_context_cache(content: str) -> str:
    """Write context to a temp file. Returns a bifrost-ctx:// key for Claude to pass around."""
    fd, path = tempfile.mkstemp(prefix="bifrost_ctx_", suffix=".txt")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(content)
    return f"{CONTEXT_KEY_PREFIX}{path}"


def resolve_context(context: str) -> str:
    """Resolve a bifrost-ctx:// key to content. Pass-through for raw strings."""
    if not context.startswith(CONTEXT_KEY_PREFIX):
        return context
    path = context[len(CONTEXT_KEY_PREFIX):]
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return ""  # cache file cleaned up — degrade gracefully


def read_project_context(
    project_path: str,
    task: str = "",
    max_total_chars: int | None = None,
) -> str:
    """Read source files into a context string.

    When task is provided, selects only files relevant to that task (~10k token budget).
    Without task, falls back to mtime-sorted full read (~100k token budget).
    Results are disk-cached by content hash — same inputs on repeated calls are instant.
    """
    root = Path(project_path)
    task_words = _task_words(task)
    budget = max_total_chars or (TASK_BUDGET_CHARS if task_words else FULL_BUDGET_CHARS)

    candidates = []
    newest_mtime = 0.0
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if p.suffix not in INCLUDE_EXTENSIONS:
            continue
        if any(skip in p.parts for skip in SKIP_DIRS):
            continue
        mtime = p.stat().st_mtime
        if mtime > newest_mtime:
            newest_mtime = mtime
        candidates.append(p)

    # Return cached result if inputs haven't changed
    cache_file = _stable_cache_path(project_path, task, newest_mtime)
    if cache_file.exists():
        return cache_file.read_text(encoding="utf-8")

    if task_words:
        scored = []
        for path in candidates:
            try:
                preview = path.read_text(encoding="utf-8", errors="ignore")[:800]
            except OSError:
                continue
            score = _score_file(path, preview, task_words)
            scored.append((score, path))
        scored.sort(key=lambda x: (-x[0], str(x[1])))
        ordered = [p for _, p in scored]
    else:
        candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        ordered = candidates

    parts = []
    total = 0

    for path in ordered:
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if len(content) > MAX_FILE_CHARS:
            continue

        relative = path.relative_to(root).as_posix()
        entry = f"# {relative}\n{content}\n"

        if total + len(entry) > budget:
            label = "task-relevant" if task_words else "all"
            parts.append(f"# [Budget reached — {total // 4:,} tokens of {label} files included]\n")
            break

        parts.append(entry)
        total += len(entry)

    result = "\n".join(parts)
    cache_file.write_text(result, encoding="utf-8")
    return result
