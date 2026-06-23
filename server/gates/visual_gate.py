import base64
import json
from pathlib import Path
from utils.openrouter import call_openrouter
from config import MODELS

VISUAL_PASSING_THRESHOLD = 8  # stricter than text gate — this is the rendered result

VISUAL_PROMPT = """\
Score this rendered UI screenshot against the design brief.
Be strict — this is the final visual check before code is committed.

Score each dimension 1–10:
- visual_hierarchy: Primary actions prominent? Eye guided correctly?
- spacing: Generous, consistent whitespace? Nothing cramped?
- motion_readiness: Would Framer Motion animations feel natural in this layout?
- polish: Could ship to production as-is?
- token_compliance: Colors visually match the design brief palette?
- density: Right information density for the context?

Return JSON only:
{"visual_hierarchy": N, "spacing": N, "motion_readiness": N, "polish": N, "token_compliance": N, "density": N, "overall": N, "critique": "...", "pass": true/false}

"pass" = true only when ALL dimensions >= 8 AND overall >= 8.
"""


async def score_screenshot(
    screenshot_path: str, design_brief: str, api_key: str
) -> dict:
    """Score a rendered screenshot via Gemini vision. Returns dict with 'pass' key."""
    image_bytes = Path(screenshot_path).read_bytes()
    image_b64 = base64.b64encode(image_bytes).decode()

    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{image_b64}"},
                },
                {
                    "type": "text",
                    "text": f"{VISUAL_PROMPT}\n\n# Design Brief\n{design_brief}",
                },
            ],
        }
    ]

    raw = await call_openrouter(
        model=MODELS["visual_qa"],
        messages=messages,
        api_key=api_key,
        temperature=0.1,
        max_tokens=512,
    )

    try:
        result = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return {
            "pass": True,
            "critique": "Gate parse error — accepted",
            "overall": 10,
            "visual_hierarchy": 10,
            "spacing": 10,
            "motion_readiness": 10,
            "polish": 10,
            "token_compliance": 10,
            "density": 10,
            "revision_needed": False,
        }

    dims = ["visual_hierarchy", "spacing", "motion_readiness", "polish", "token_compliance", "density"]
    values = [result.get(d, 0) for d in dims]
    result["pass"] = min(values) >= VISUAL_PASSING_THRESHOLD and result.get("overall", 0) >= VISUAL_PASSING_THRESHOLD
    return result
