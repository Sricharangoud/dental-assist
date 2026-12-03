from abc import ABC, abstractmethod


class LLMError(RuntimeError):
    """Raised when an LLM provider call fails or returns an invalid response."""


class LLMClient(ABC):
    """Abstract swappable interface for JSON-producing LLM providers."""

    @abstractmethod
    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a raw JSON string response given system and user prompts."""
