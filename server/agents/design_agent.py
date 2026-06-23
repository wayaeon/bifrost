from utils.openrouter import call_openrouter
from gates.design_gate import score_design_text
from config import MODELS

MAX_CRITIQUE_RETRIES = 3

DESIGN_SYSTEM_PROMPT = """\
You are a senior product designer and frontend engineer.
Aesthetic references: Linear, ClickHouse, Warp, Raycast, Vercel.
Write production-quality React + TypeScript with Framer Motion.

BEFORE writing any code:
1. State the visual hierarchy in 2 sentences
2. Identify the 3 most important interaction states
3. Score your intended design: density(1-10) motion(1-10) polish(1-10)
   If any < 7, revise your approach.

ALWAYS:
- Framer Motion for any visible state change (import from 'framer-motion')
- CSS custom properties from the project token file
- hover, focus, active, disabled states — all explicit
- Lucide React for icons (never emoji as icons)
- TypeScript — no 'any' types

NEVER:
- Generic card shadows on flat UI
- Purple/violet gradients unless in design tokens
- backdrop-filter on non-floating elements
- Inter, Roboto, Arial, Space Grotesk as primary font

After your code, add a self-critique comment block:
// CRITIQUE: what works | what could be stronger | one revision with more time
"""


async def run_design_agent(
    task: str,
    context: str,
    references: list[str],
    premium: bool,
    api_key: str,
) -> str:
    """Generate a UI component. premium=True routes to Claude Opus 4.8 for complex layouts.
    Runs self-critique gate and retries up to MAX_CRITIQUE_RETRIES times."""
    model = MODELS["design_premium"] if premium else MODELS["design"]

    ref_block = ""
    if references:
        ref_block = "\n\n# Design References\n" + "\n\n".join(
            f"Reference {i+1}:\n{r}" for i, r in enumerate(references)
        )

    messages = [
        {
            "role": "user",
            "content": (
                f"{DESIGN_SYSTEM_PROMPT}\n\n"
                f"# Codebase Context\n{context}"
                f"{ref_block}\n\n"
                f"# Task\n{task}"
            ),
        }
    ]

    result = ""
    for attempt in range(MAX_CRITIQUE_RETRIES + 1):
        result = await call_openrouter(model=model, messages=messages, api_key=api_key)

        gate = await score_design_text(result, task, api_key)

        if gate["pass"]:
            break

        messages.append({"role": "assistant", "content": result})
        messages.append({
            "role": "user",
            "content": (
                f"Your output scored {gate['min_score']}/10 minimum. "
                f"Critique: {gate.get('critique', '')}. "
                "Revise — focus on the lowest-scoring dimensions."
            ),
        })

    return result
