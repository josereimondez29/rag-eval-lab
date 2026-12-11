"""Configuración del proveedor OpenAI-compatible leída de .env (sin dependencias)."""

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env(path: Path | None = None) -> None:
    """Carga KEY=VALUE de .env sin pisar variables ya exportadas."""
    env_file = path or ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass
class LLMConfig:
    base_url: str
    api_key: str
    model: str
    timeout: float = 30.0

    @property
    def enabled(self) -> bool:
        return bool(self.api_key and self.model)


def llm_config() -> LLMConfig:
    load_env()
    return LLMConfig(
        base_url=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        api_key=os.environ.get("OPENAI_API_KEY", ""),
        model=os.environ.get("MODEL", ""),
        timeout=float(os.environ.get("LLM_TIMEOUT", "30")),
    )
