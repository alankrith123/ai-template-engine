"""Pick the LLM provider from settings: Ollama by default, Gemini when GEMINI_API_KEY is set."""

from functools import lru_cache

from app.config import settings
from app.llm.base import LLMError, LLMProvider, LLMStatus

__all__ = ["LLMError", "LLMProvider", "LLMStatus", "get_llm"]


@lru_cache(maxsize=1)
def get_llm() -> LLMProvider:
    provider = settings.llm_provider
    if provider == "auto":
        provider = "gemini" if settings.gemini_api_key else "ollama"
    if provider == "gemini":
        from app.llm.gemini import GeminiProvider

        return GeminiProvider(settings.gemini_api_key, settings.gemini_model, settings.llm_timeout_seconds)
    if provider == "fake":
        from app.llm.fake import FakeProvider

        return FakeProvider()
    from app.llm.ollama import OllamaProvider

    return OllamaProvider(settings.ollama_url, settings.ollama_model, settings.llm_timeout_seconds)
