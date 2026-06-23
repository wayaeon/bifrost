from pathlib import Path

SKIP_DIRS = {"node_modules", "dist", ".git", "__pycache__", ".next", "build", "coverage"}
INCLUDE_EXTENSIONS = {
    ".ts", ".tsx", ".js", ".jsx", ".css", ".json", ".md",
    ".py", ".prisma", ".sql", ".yaml", ".yml", ".toml", ".graphql",
}
MAX_FILE_CHARS = 50_000  # skip files larger than this (e.g. data.ts with 800+ cities)


def read_project_context(project_path: str, max_total_chars: int = 400_000) -> str:
    """Read all source files from a project, returning them as a single context string.

    Skips node_modules, dist, .git, and files larger than MAX_FILE_CHARS.
    Sorts by mtime descending so recently-touched files win the context budget.
    Truncates total output at max_total_chars to stay within model context limits.
    """
    root = Path(project_path)
    parts = []
    total = 0

    candidates = [
        p for p in root.rglob("*")
        if p.is_file()
        and p.suffix in INCLUDE_EXTENSIONS
        and not any(skip in p.parts for skip in SKIP_DIRS)
    ]
    # most recently modified first — relevant files win the context budget
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    for path in candidates:
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        if len(content) > MAX_FILE_CHARS:
            continue

        relative = path.relative_to(root).as_posix()
        entry = f"# {relative}\n{content}\n"

        if total + len(entry) > max_total_chars:
            parts.append("# [Context truncated — remaining files omitted]\n")
            break

        parts.append(entry)
        total += len(entry)

    return "\n".join(parts)
