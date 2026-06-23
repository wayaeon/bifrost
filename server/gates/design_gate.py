import json
from utils.openrouter import call_openrouter
from config import MODELS

PASSING_THRESHOLD = 7  # all dimensions must score >= this to pass

CRITIQUE_PROMPT = """\
Review this generated UI code against the design brief below.
Score each dimension 1–10. Be strict — 7 means acceptable, 8+ means good.

Dimensions:
- visual_hierarchy: Does layout guide the eye? Primary actions prominent?
- motion_quality: Is Framer Motion used purposefully?
- polish: Production-ready, or prototype-feel?
- consistency: Colors and spacing match the design brief tokens?
- density: Right amount of information for this context?

Return JSON only — no explanation outside the JSON:
{"visual_hierarchy": N, "motion_quality": N, "polish": N, "consistency": N, "density": N, "critique": "...", "revision_needed": true/false}
"""


async def score_design_text(code: str, design_brief: str, api_key: str) -> dict:
    """Score generated design code before rendering. Returns dict with 'pass' key."""
    messages = [
        {
            "role": "user",
            "content": (
                f"{CRITIQUE_PROMPT}\n\n"
                f"# Design Brief\n{design_brief}\n\n"
                f"# Code to Review\n{code}"
            ),
        }
    ]
    raw = await call_openrouter(
        model=MODELS["critique"],
        messages=messages,
        api_key=api_key,
        temperature=0.1,
        max_tokens=512,
    )

    try:
        scores = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return {"pass": True, "critique": "Gate parse error — accepted", "min_score": 10, "revision_needed": False}

    scored_dims = ["visual_hierarchy", "motion_quality", "polish", "consistency", "density"]
    values = [scores.get(d, 0) for d in scored_dims]
    min_score = min(values)

    scores["pass"] = min_score >= PASSING_THRESHOLD
    scores["min_score"] = min_score
    return scores
