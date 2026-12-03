import time
import httpx

from app.llm.base import LLMClient, LLMError


class GroqLLMClient(LLMClient):
    """Groq API client using OpenAI-compatible chat completions endpoint."""

    API_URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(
        self,
        api_key: str,
        model: str = "openai/gpt-oss-20b",
        timeout_seconds: float = 30.0,
        max_rate_limit_retries: int = 4,
    ) -> None:
        if not api_key or api_key == "your_groq_api_key_here":
            raise LLMError("LLM_API_KEY is not configured for GroqLLMClient.")
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.max_rate_limit_retries = max_rate_limit_retries

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        """Call Groq chat completions with JSON object response format and 429 backoff."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                for attempt in range(self.max_rate_limit_retries + 1):
                    response = client.post(self.API_URL, headers=headers, json=payload)
                    if response.status_code == 429 and attempt < self.max_rate_limit_retries:
                        retry_after = response.headers.get("retry-after")
                        delay = float(retry_after) if retry_after else (2.0 * (2 ** attempt))
                        time.sleep(min(delay, 20.0))
                        continue
                    response.raise_for_status()
                    data = response.json()
                    return data["choices"][0]["message"]["content"]
                raise LLMError("Groq API rate limit exceeded after retries.")
        except httpx.HTTPError as exc:
            raise LLMError(f"Groq API HTTP error: {exc}") from exc
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMError(f"Unexpected Groq API response structure: {exc}") from exc
