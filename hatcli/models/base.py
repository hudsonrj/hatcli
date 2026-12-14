"""Modelos de dados para Custom Models."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional, List
import json
import re
from pathlib import Path
from datetime import datetime


MAX_INLINE_CONTEXT = 8000
_EMBEDDED_CONTEXT = re.compile(
    r"\n*--- CONTEÚDO DE REFERÊNCIA ---.*--- FIM DO CONTEÚDO ---", re.S
)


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

    def build_system_prompt(self, has_rag: bool = False) -> str:
        """System prompt final, sem repetir contexto/regras já embutidos.

        Documentos grandes saem do prompt quando há índice RAG: só os trechos
        relevantes são enviados a cada pergunta.
        """
        prompt = self.config.system_prompt
        context = self.config.context_content
        if has_rag and len(context) > MAX_INLINE_CONTEXT:
            prompt = _EMBEDDED_CONTEXT.sub("", prompt)
            context = ""
        parts = [prompt]
        if context and context.strip() not in prompt:
            parts.append(f"\n--- CONTEXTO CARREGADO ---\n{context}\n--- FIM DO CONTEXTO ---")
        rules = [r for r in self.config.rules if r not in prompt]
        if rules:
            parts.append("\n--- REGRAS DE COMPORTAMENTO ---")
            parts += [f"{i}. {rule}" for i, rule in enumerate(rules, 1)]
        return "\n".join(parts)
