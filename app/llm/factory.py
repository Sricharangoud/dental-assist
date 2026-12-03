from app.config import Settings, get_settings
from app.llm.base import LLMClient, LLMError
from app.llm.groq_client import GroqLLMClient


def get_llm_client(settings: Settings | None = None) -> LLMClient:
    """Factory returning the configured LLMClient implementation."""
    cfg = settings or get_settings()
    provider = cfg.llm_provider.lower().strip()
    if provider == "groq":
        return GroqLLMClient(api_key=cfg.llm_api_key, model=cfg.llm_model)
    raise LLMError(f"Unsupported LLM_PROVIDER: {cfg.llm_provider}")
