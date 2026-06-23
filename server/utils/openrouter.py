import asyncio
import httpx

OPENROUTER_BASE = "https://openrouter.ai/api/v1"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
MAX_RETRIES = 3


async def call_openrouter(
    model: str,
    messages: list[dict],
    api_key: str,
    temperature: float = 0.2,
    max_tokens: int = 8192,
    timeout: float = 120.0,
) -> str:
    """Call any model via OpenRouter. Returns the text content of the response."""
    if not api_key or not isinstance(api_key, str):
        raise ValueError("api_key must be a non-empty string")

    for attempt in range(MAX_RETRIES):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{OPENROUTER_BASE}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "HTTP-Referer": "https://github.com/wayaa",
                        "X-Title": "bifrost",
                    },
                    json={
                        "model": model,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                )
                if response.status_code in RETRYABLE_STATUS and attempt < MAX_RETRIES - 1:
                    await asyncio.sleep(2 ** attempt)
                    continue
                response.raise_for_status()
                data = response.json()
                choices = data.get("choices", [])
                if not choices:
                    raise ValueError(f"Unexpected OpenRouter response: missing choices. Got: {data}")
                content = choices[0].get("message", {}).get("content")
                if content is None:
                    raise ValueError(f"Unexpected OpenRouter response: missing content. Got: {data}")
                return content
        except httpx.TimeoutException:
            if attempt < MAX_RETRIES - 1:
                await asyncio.sleep(2 ** attempt)
                continue
            raise
