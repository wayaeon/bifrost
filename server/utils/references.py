# Aesthetic family → reference URLs for the Research Agent.
# Claude-in-Chrome screenshots these, Gemini vision picks the best 2.
REFERENCE_URLS: dict[str, list[str]] = {
    "data-dense-pro": [
        "https://clickhouse.com/docs",
        "https://vercel.com/analytics",
        "https://linear.app",
        "https://grafana.com",
        "https://datadoghq.com",
    ],
    "editorial-minimalism": [
        "https://linear.app",
        "https://notion.so",
        "https://stripe.com/docs",
        "https://rauchg.com",
        "https://paulgraham.com",
    ],
    "terminal-core": [
        "https://warp.dev",
        "https://ollama.com",
        "https://fig.io",
        "https://charm.sh",
        "https://ghostty.org",
    ],
    "warm-editorial": [
        "https://anthropic.com",
        "https://substack.com",
        "https://are.na",
        "https://readwise.io",
        "https://buttondown.email",
    ],
    "cinematic-dark": [
        "https://runwayml.com",
        "https://elevenlabs.io",
        "https://midjourney.com",
        "https://pika.art",
        "https://sora.com",
    ],
    "glass-soft-futurism": [
        "https://arc.net",
        "https://raycast.com",
        "https://craft.do",
        "https://framer.com",
        "https://linear.app",
    ],
    "playful-color": [
        "https://figma.com",
        "https://lottiefiles.com",
        "https://rive.app",
        "https://spline.design",
        "https://www.bento.me",
    ],
    "neon-brutalist": [
        "https://theverge.com",
        "https://poolside.ai",
        "https://val.town",
        "https://zed.dev",
        "https://tldraw.com",
    ],
}

FALLBACK_URLS = [
    "https://vercel.com",
    "https://linear.app",
    "https://stripe.com",
]


def get_reference_urls(aesthetic_family: str) -> list[str]:
    """Return reference URLs for a given aesthetic family. Falls back to general refs."""
    key = aesthetic_family.lower().replace(" ", "-").replace("_", "-")
    return REFERENCE_URLS.get(key, FALLBACK_URLS)
