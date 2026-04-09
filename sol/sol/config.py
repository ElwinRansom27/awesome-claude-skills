"""Configuration management for Sol."""

from __future__ import annotations

import os
from pathlib import Path

import yaml


DEFAULT_CONFIG = {
    "llm": {
        "backend": "ollama",
        "ollama": {
            "model": "llama3.2",
            "base_url": "http://localhost:11434",
            "temperature": 0.7,
        },
        "claude": {
            "model": "claude-sonnet-4-6-20250514",
            "api_key": "",
            "temperature": 0.7,
            "max_tokens": 2048,
        },
    },
    "embeddings": {
        "provider": "local",
        "model": "all-MiniLM-L6-v2",
    },
    "ingestion": {
        "journals_dir": "~/journals",
        "supported_formats": [".txt", ".md", ".json", ".pdf"],
        "chunk_size": 512,
        "chunk_overlap": 64,
        "date_extraction": True,
    },
    "vector_store": {
        "path": "~/.sol/chromadb",
        "collection": "journal_entries",
    },
    "profile": {
        "path": "~/.sol/profile.yaml",
    },
    "interview": {
        "enabled": True,
        "max_questions_per_session": 5,
        "topics": [
            "values_and_beliefs",
            "emotional_patterns",
            "relationships",
            "goals_and_aspirations",
            "communication_style",
            "humor_and_interests",
            "decision_making",
            "worldview",
        ],
    },
    "interfaces": {
        "cli": {"enabled": True},
        "web": {"enabled": False, "port": 7860, "share": False},
        "voice": {"enabled": False, "stt_model": "base", "tts_voice": "en_US-lessac-medium"},
        "imessage": {"enabled": False, "poll_interval": 5, "allowed_contacts": []},
    },
}

SOL_DIR = Path.home() / ".sol"
CONFIG_LOCATIONS = [
    Path("config.yaml"),
    Path("sol/config.yaml"),
    SOL_DIR / "config.yaml",
]


def _deep_merge(base: dict, override: dict) -> dict:
    """Merge override into base, recursively."""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config(config_path: str | None = None) -> dict:
    """Load configuration from file, falling back to defaults."""
    config = DEFAULT_CONFIG.copy()

    if config_path:
        path = Path(config_path).expanduser()
        if path.exists():
            with open(path) as f:
                user_config = yaml.safe_load(f) or {}
            config = _deep_merge(config, user_config)
            return config

    for loc in CONFIG_LOCATIONS:
        path = loc.expanduser()
        if path.exists():
            with open(path) as f:
                user_config = yaml.safe_load(f) or {}
            config = _deep_merge(config, user_config)
            break

    # Environment variable overrides
    if api_key := os.environ.get("ANTHROPIC_API_KEY"):
        config["llm"]["claude"]["api_key"] = api_key

    return config


def ensure_dirs(config: dict) -> None:
    """Create necessary directories."""
    SOL_DIR.mkdir(parents=True, exist_ok=True)
    Path(config["vector_store"]["path"]).expanduser().mkdir(parents=True, exist_ok=True)
    Path(config["ingestion"]["journals_dir"]).expanduser().mkdir(parents=True, exist_ok=True)
