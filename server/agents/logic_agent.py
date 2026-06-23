from utils.openrouter import call_openrouter
from config import MODELS

LOGIC_SYSTEM_PROMPT = """\
You are an expert TypeScript/React developer.
Write clean, fully-typed, production-ready code.
Follow the patterns exactly as shown in the codebase context.
Never introduce new dependencies without noting them explicitly.
Always export types alongside implementations.
Return ONLY the code — no explanations, no markdown fences."""


async def run_logic_agent(task: str, context: str, api_key: str) -> str:
    """Generate business logic / data processing code via DeepSeek."""
    messages = [
        {
            "role": "user",
            "content": (
                f"{LOGIC_SYSTEM_PROMPT}\n\n"
                f"# Codebase Context\n{context}\n\n"
                f"# Task\n{task}"
            ),
        }
    ]
    return await call_openrouter(
        model=MODELS["code"],
        messages=messages,
        api_key=api_key,
        temperature=0.1,
    )
