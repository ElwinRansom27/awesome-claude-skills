"""Claude API backend - higher quality, requires API key."""

from __future__ import annotations

import os

from sol.llm.base import LLMBackend, Message


class ClaudeBackend(LLMBackend):
    def __init__(self, config: dict):
        claude_cfg = config["llm"]["claude"]
        self.model = claude_cfg["model"]
        self.temperature = claude_cfg.get("temperature", 0.7)
        self.max_tokens = claude_cfg.get("max_tokens", 2048)
        api_key = claude_cfg.get("api_key") or os.environ.get("ANTHROPIC_API_KEY", "")

        try:
            import anthropic
            self.client = anthropic.Anthropic(api_key=api_key)
        except ImportError:
            raise ImportError(
                "Claude backend requires the anthropic package. "
                "Install with: pip install 'sol[claude]'"
            )

    def _split_system(self, messages: list[Message]) -> tuple[str, list[dict]]:
        """Separate system message from conversation messages."""
        system = ""
        conversation = []
        for m in messages:
            if m.role == "system":
                system = m.content
            else:
                conversation.append({"role": m.role, "content": m.content})
        return system, conversation

    def generate(self, messages: list[Message], temperature: float | None = None) -> str:
        system, conversation = self._split_system(messages)
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=conversation,
            temperature=temperature or self.temperature,
        )
        return response.content[0].text

    def stream(self, messages: list[Message], temperature: float | None = None):
        system, conversation = self._split_system(messages)
        with self.client.messages.stream(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=conversation,
            temperature=temperature or self.temperature,
        ) as stream:
            for text in stream.text_stream:
                yield text

    def is_available(self) -> bool:
        try:
            self.client.models.list()
            return True
        except Exception:
            return False
