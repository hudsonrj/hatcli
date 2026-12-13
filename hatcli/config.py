"""Configuração da hatcli, lida via variáveis de ambiente e arquivo .env."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional

try:
    from dotenv import load_dotenv  # type: ignore

    load_dotenv()
except Exception:  # pragma: no cover - dotenv opcional
    pass


@dataclass
class HatConfig:
    provider: str = os.getenv("DEFAULT_PROVIDER", "ollama")
    model: str = os.getenv("DEFAULT_MODEL", "llama3.2:1b")
    openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY")
    anthropic_api_key: Optional[str] = os.getenv("ANTHROPIC_API_KEY")
    google_api_key: Optional[str] = os.getenv("GOOGLE_API_KEY")
    hatcli_api_key: Optional[str] = os.getenv("HATCLI_API_KEY") or os.getenv("OLLAMA_KEY")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "https://api.hatkg.com")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
    max_tokens: int = int(os.getenv("MAX_TOKENS", "4096"))
    temperature: float = float(os.getenv("TEMPERATURE", "0.7"))
    system_prompt: Optional[str] = os.getenv("HATCLI_SYSTEM_PROMPT")

    def validate(self) -> list[str]:
        """Retorna lista de problemas de configuração (vazia se estiver ok)."""
        problems: list[str] = []
        if self.provider == "openai" and not self.openai_api_key:
            problems.append("OPENAI_API_KEY não configurada")
        if self.provider == "anthropic" and not self.anthropic_api_key:
            problems.append("ANTHROPIC_API_KEY não configurada")
        if self.provider == "google" and not self.google_api_key:
            problems.append("GOOGLE_API_KEY não configurada")
        if self.provider == "ollama" and not self.hatcli_api_key:
            problems.append("HATCLI_API_KEY (ou OLLAMA_KEY) não configurada")
        return problems


CONFIG = HatConfig()
