from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./data/rcm_denials.db"
    llm_provider: str = "groq"
    llm_api_key: str = ""
    llm_model: str = "llama-3.1-8b-instant"

    kb_dir: str = "data/kb"
    faiss_index_dir: str = "data/faiss_index"
    embedding_model: str = "all-MiniLM-L6-v2"
    rag_top_k: int = 4
    rag_confidence_threshold: float = 0.35


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
