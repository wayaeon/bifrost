from utils.openrouter import call_openrouter
from config import MODELS

BRIEF_PROMPT = """\
You are a design systems expert. Generate a concise DESIGN.md file for this project.

The DESIGN.md must include exactly these sections:
1. # Design System — {project_name}
2. ## Aesthetic Family — name the family and 1 reference product
3. ## Palette — extract exact hex values from the codebase context
4. ## Typography — specify font stack; NEVER include Inter, Roboto, Arial, Space Grotesk
5. ## Motion — Framer Motion config: spring stiffness, damping, transition defaults
6. ## Component Standards — 3-5 rules specific to this project type
7. ## Anti-patterns — 5 hard-banned patterns for this aesthetic family

Be specific. No generic advice. Extract real values from the codebase context.
Return the DESIGN.md content only — no explanation.
"""


async def generate_design_brief(
    project_name: str,
    context: str,
    aesthetic_family: str,
    api_key: str,
) -> str:
    """Generate a DESIGN.md brief autonomously from project context."""
    messages = [
        {
            "role": "user",
            "content": (
                BRIEF_PROMPT.replace("{project_name}", project_name) + "\n\n"
                f"Aesthetic family to use: {aesthetic_family}\n\n"
                f"# Codebase Context (extract colors, fonts, patterns from here)\n{context}"
            ),
        }
    ]
    return await call_openrouter(
        model=MODELS["brief"],
        messages=messages,
        api_key=api_key,
        temperature=0.3,
    )
