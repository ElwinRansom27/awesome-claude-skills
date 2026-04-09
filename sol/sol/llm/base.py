"""Abstract base class for LLM backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Message:
    role: str  # "system", "user", "assistant"
    content: str


class LLMBackend(ABC):
    """Abstract LLM backend interface."""

    @abstractmethod
    def generate(self, messages: list[Message], temperature: float | None = None) -> str:
        """Generate a response from a list of messages."""
        ...

    @abstractmethod
    def stream(self, messages: list[Message], temperature: float | None = None):
        """Stream a response token-by-token. Yields string chunks."""
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """Check if this backend is currently available."""
        ...
