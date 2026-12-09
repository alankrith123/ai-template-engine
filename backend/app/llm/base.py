"""Common interface for LLM providers."""

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol


class LLMError(Exception):
    """The model is unreachable, misconfigured, or returned an error. The message is shown to users."""


@dataclass
class LLMStatus:
    provider: str
    model: str
    ready: bool
    detail: str = ""


class LLMProvider(Protocol):
    name: str
    model: str

    async def complete(
        self, prompt: str, *, system: str = "", temperature: float = 0.4, max_tokens: int = 1024, json_mode: bool = False
    ) -> str:
        """Return the whole reply."""
        ...

    def stream(
        self, prompt: str, *, system: str = "", temperature: float = 0.4, max_tokens: int = 1024
    ) -> AsyncIterator[str]:
        """Yield the reply in pieces as the model writes it."""
        ...

    async def status(self) -> LLMStatus:
        ...
