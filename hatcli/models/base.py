"""Modelos de dados para Custom Models."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional, List
import json
from pathlib import Path
from datetime import datetime


@dataclass
class ModelConfig:
    """Configuração de um modelo customizado."""

    name: str
    description: str
    base_model: str  # ex: llama3.2:1b, qwen4:35b-a3b
    system_prompt: str
    context_files: List[str] = field(default_factory=list)  # caminhos de arquivos
    context_content: str = ""  # conteúdo injetado dos arquivos
    enabled_skills: List[str] = field(default_factory=list)  # skills permitidas
    rules: List[str] = field(default_factory=list)  # regras de comportamento
    temperature: float = 0.7
    max_tokens: int = 4096
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    version: str = "1.0.0"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "ModelConfig":
        return cls(**data)

    def save_to_file(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load_from_file(cls, path: Path) -> "ModelConfig":
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls.from_dict(data)


class CustomModel:
    """Um modelo customizado pronto para uso."""

    def __init__(self, config: ModelConfig) -> None:
        self.config = config

    @property
    def name(self) -> str:
        return self.config.name

    @property
    def description(self) -> str:
        return self.config.description

    @property
    def base_model(self) -> str:
        return self.config.base_model

    def build_system_prompt(self) -> str:
        """Constrói o system prompt final incluindo contexto e regras."""
        parts = [self.config.system_prompt]

        if self.config.context_content:
            parts.append(f"\n--- CONTEXTO CARREGADO ---\n{self.config.context_content}\n--- FIM DO CONTEXTO ---")

        if self.config.rules:
            parts.append("\n--- REGRAS DE COMPORTAMENTO ---")
            for i, rule in enumerate(self.config.rules, 1):
                parts.append(f"{i}. {rule}")
            parts.append("--- FIM DAS REGRAS ---")

        if self.config.enabled_skills:
            parts.append(f"\n--- SKILLS DISPONÍVEIS ---\n{', '.join(self.config.enabled_skills)}")
            parts.append("Use apenas as skills listadas acima quando apropriado.")

        return "\n".join(parts)
