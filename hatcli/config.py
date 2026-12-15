"""Configuração: variáveis de ambiente > .env do projeto confiável > ~/.hatcli/.env."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import dotenv_values

from . import paths

PROVIDERS = ("hatkg", "ollama", "openai", "anthropic", "grok", "claude-cli", "codex-cli")
HATKG_ALIASES = ("hatkg", "ollama")
DEFAULT_MODELS = {
    "hatkg": "qwen3.5:9b",
    "ollama": "llama3.2:1b",
    "grok": "grok-4",
    "claude-cli": "sonnet",
    "codex-cli": "gpt-5-codex",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-haiku-4-5-20251001",
}
DEFAULT_OLLAMA_URL = "https://api.hatkg.com"


def read_values() -> dict[str, str]:
    values: dict[str, str] = {}
    files = [paths.env_file()]
    if paths.is_trusted():
        files.append(Path.cwd() / ".env")
    for file in files:
        if file.is_file():
            values.update({k: v for k, v in dotenv_values(file).items() if v})
    values.update({k: v for k, v in os.environ.items() if v})
    return values


def setting(name: str, default: str = "") -> str:
    """Valor de uma variável: do ambiente ou do .env (do usuário, e do projeto se for confiável)."""
    return read_values().get(name, default)


def _number(value, cast, default):
    try:
        return cast(value)
    except (TypeError, ValueError):
        return default


@dataclass
class HatConfig:
    provider: str = "ollama"
    model: str = "llama3.2:1b"
    openai_api_key: Optional[str] = None
    openai_base_url: str = "https://api.openai.com/v1"
    anthropic_api_key: Optional[str] = None
    hatcli_api_key: Optional[str] = None
    xai_api_key: Optional[str] = None
    xai_base_url: str = "https://api.x.ai/v1"
    ollama_base_url: str = DEFAULT_OLLAMA_URL
    max_tokens: int = 4096
    temperature: float = 0.7
    num_ctx: int = 16384
    profile: str = "dev"  # perfil de uso: dev | gestor | analista | projetos | area
    auto_agent: bool = True  # escolhe sozinho o agente especialista de cada pedido
    timeout: float = 1800.0
    system_prompt: Optional[str] = None
    theme: str = "hatcli"

    @classmethod
    def load(cls) -> "HatConfig":
        v = read_values()
        provider = v.get("DEFAULT_PROVIDER", "hatkg").lower()
        model = v.get("DEFAULT_MODEL")
        if provider in HATKG_ALIASES:
            model = v.get("OLLAMA_MODEL") or model
        return cls(
            provider=provider,
            model=model or DEFAULT_MODELS.get(provider, ""),
            openai_api_key=v.get("OPENAI_API_KEY"),
            openai_base_url=v.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            anthropic_api_key=v.get("ANTHROPIC_API_KEY"),
            hatcli_api_key=v.get("HATCLI_API_KEY") or v.get("OLLAMA_KEY"),
            xai_api_key=v.get("XAI_API_KEY"),
            xai_base_url=v.get("XAI_BASE_URL", "https://api.x.ai/v1"),
            ollama_base_url=v.get("OLLAMA_BASE_URL", DEFAULT_OLLAMA_URL),
            max_tokens=_number(v.get("MAX_TOKENS"), int, 4096),
            temperature=_number(v.get("TEMPERATURE"), float, 0.7),
            num_ctx=_number(v.get("HATCLI_NUM_CTX"), int, 16384),
            profile=(v.get("HATCLI_PROFILE") or "dev").strip().lower(),
            auto_agent=v.get("HATCLI_AUTO_AGENT", "1").strip().lower() not in ("0", "false", "off", "no", "nao"),
            timeout=_number(v.get("HATCLI_TIMEOUT"), float, 1800.0),
            system_prompt=v.get("HATCLI_SYSTEM_PROMPT"),
            theme=v.get("HATCLI_THEME", "hatcli"),
        )

    def validate(self) -> list[str]:
        """Lista de problemas de configuração (vazia se estiver ok)."""
        if self.provider not in PROVIDERS:
            return [f"Provedor não suportado: {self.provider}"]
        if self.provider == "openai" and not self.openai_api_key:
            return ["OPENAI_API_KEY não configurada"]
        if self.provider == "anthropic" and not self.anthropic_api_key:
            return ["ANTHROPIC_API_KEY não configurada"]
        if self.provider == "grok" and not self.xai_api_key:
            return ["XAI_API_KEY não configurada"]
        if self.provider in ("claude-cli", "codex-cli"):
            binary = self.provider.split("-")[0]
            return [] if shutil.which(binary) else [f"o CLI '{binary}' não está instalado"]
        if self.provider in HATKG_ALIASES and not self.hatcli_api_key:
            local = any(h in self.ollama_base_url for h in ("localhost", "127.0.0.1"))
            if not local:
                return ["HATCLI_API_KEY não configurada"]
        return []


def save_user_env(values: dict[str, str]) -> Path:
    """Atualiza ~/.hatcli/.env preservando as chaves não informadas."""
    file = paths.env_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    current = {k: v for k, v in dotenv_values(file).items() if v} if file.is_file() else {}
    current.update({k: v for k, v in values.items() if v})
    text = "".join(f"{k}={_quote(v)}\n" for k, v in current.items())
    fd = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.chmod(file, 0o600)
    return file


def _quote(value: str) -> str:
    if any(c in value for c in " #'\"\n"):
        return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"
    return value


CONFIG = HatConfig.load()


def reload_config() -> HatConfig:
    """Recarrega o CONFIG no mesmo objeto (quem o importou enxerga a mudança)."""
    CONFIG.__dict__.update(HatConfig.load().__dict__)
    return CONFIG
