"""LLM backend router - selects and initializes the right backend."""

from sol.llm.base import LLMBackend


def get_llm_backend(config: dict) -> LLMBackend:
    """Get the configured LLM backend."""
    backend_name = config["llm"]["backend"]

    if backend_name == "ollama":
        from sol.llm.ollama_backend import OllamaBackend
        return OllamaBackend(config)
    elif backend_name == "claude":
        from sol.llm.claude_backend import ClaudeBackend
        return ClaudeBackend(config)
    else:
        raise ValueError(f"Unknown LLM backend: {backend_name}. Use 'ollama' or 'claude'.")
