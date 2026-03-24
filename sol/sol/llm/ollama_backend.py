"""Ollama LLM backend - fully free and local."""

from __future__ import annotations

import ollama as ollama_lib

from sol.llm.base import LLMBackend, Message


class OllamaBackend(LLMBackend):
    def __init__(self, config: dict):
        ollama_cfg = config["llm"]["ollama"]
        self.model = ollama_cfg["model"]
        self.temperature = ollama_cfg.get("temperature", 0.7)
        self.client = ollama_lib.Client(host=ollama_cfg.get("base_url", "http://localhost:11434"))

    def _to_ollama_messages(self, messages: list[Message]) -> list[dict]:
        return [{"role": m.role, "content": m.content} for m in messages]

    def generate(self, messages: list[Message], temperature: float | None = None) -> str:
        response = self.client.chat(
            model=self.model,
            messages=self._to_ollama_messages(messages),
            options={"temperature": temperature or self.temperature},
        )
        return response["message"]["content"]

    def stream(self, messages: list[Message], temperature: float | None = None):
        stream = self.client.chat(
            model=self.model,
            messages=self._to_ollama_messages(messages),
            options={"temperature": temperature or self.temperature},
            stream=True,
        )
        for chunk in stream:
            if content := chunk.get("message", {}).get("content", ""):
                yield content

    def is_available(self) -> bool:
        try:
            self.client.list()
            return True
        except Exception:
            return False
