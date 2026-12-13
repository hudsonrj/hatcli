"""Construtor de modelos customizados.

Carrega arquivos, skills, regras e assuntos, e gera um system prompt
especializado para criar um modelo especialista em um tópico específico.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from .base import ModelConfig
from .registry import model_registry, MODELS_DIR
from ..tools import read_file, list_files, grep_files
from ..skills.registry import skill_registry


class ModelBuilder:
    """Constrói modelos customizados passo a passo."""

    def __init__(self) -> None:
        self.name: Optional[str] = None
        self.description: Optional[str] = None
        self.base_model: str = "llama3.2:1b"
        self.system_prompt: str = ""
        self.context_files: List[str] = []
        self.context_content: str = ""
        self.enabled_skills: List[str] = []
        self.rules: List[str] = []
        self.temperature: float = 0.7
        self.max_tokens: int = 4096

    def set_basic_info(
        self,
        name: str,
        description: str,
        base_model: str = "llama3.2:1b",
    ) -> "ModelBuilder":
        self.name = name
        self.description = description
        self.base_model = base_model
        return self

    def set_system_prompt(self, prompt: str) -> "ModelBuilder":
        self.system_prompt = prompt
        return self

    def add_context_file(self, path: str) -> "ModelBuilder":
        """Adiciona um arquivo de contexto (será lido e injetado no system prompt)."""
        self.context_files.append(path)
        return self

    def load_context_files(self) -> "ModelBuilder":
        """Lê todos os arquivos de contexto adicionados e junta o conteúdo."""
        partes = []
        for path in self.context_files:
            try:
                conteudo = read_file(path)
                partes.append(f"\n### Arquivo: {path}\n{conteudo}")
            except Exception as exc:  # pragma: no cover
                partes.append(f"\n### Arquivo: {path}\n[ERRO ao ler: {exc}]")
        self.context_content = "\n".join(partes)
        return self

    def add_skill(self, skill_name: str) -> "ModelBuilder":
        """Adiciona uma skill ao modelo (deve estar registrada)."""
        if skill_registry.get(skill_name):
            self.enabled_skills.append(skill_name)
        return self

    def add_skills(self, skill_names: List[str]) -> "ModelBuilder":
        for nome in skill_names:
            self.add_skill(nome)
        return self

    def add_rule(self, rule: str) -> "ModelBuilder":
        self.rules.append(rule)
        return self

    def add_rules(self, rules: List[str]) -> "ModelBuilder":
        for regra in rules:
            self.add_rule(regra)
        return self

    def set_temperature(self, value: float) -> "ModelBuilder":
        self.temperature = value
        return self

    def set_max_tokens(self, value: int) -> "ModelBuilder":
        self.max_tokens = value
        return self

    def generate_specialized_prompt(self) -> str:
        """Gera o system prompt especializado combinando tudo."""
        partes = []

        if self.system_prompt:
            partes.append(self.system_prompt)

        if self.context_content:
            partes.append(f"\n--- CONTEÚDO DE REFERÊNCIA ---\n{self.context_content}\n--- FIM DO CONTEÚDO ---")

        if self.rules:
            partes.append("\n--- REGRAS OBRIGATÓRIAS ---")
            for i, regra in enumerate(self.rules, 1):
                partes.append(f"{i}. {regra}")
            partes.append("--- FIM DAS REGRAS ---")

        if self.enabled_skills:
            partes.append(f"\n--- SKILLS HABILITADAS ---\n{', '.join(self.enabled_skills)}")
            partes.append("Use essas skills quando apropriado para resolver tarefas.")

        return "\n".join(partes)

    def build(self) -> ModelConfig:
        """Cria e registra o ModelConfig."""
        if not self.name:
            raise ValueError("Nome do modelo é obrigatório.")
        if not self.description:
            raise ValueError("Descrição do modelo é obrigatório.")

        system_prompt_final = self.generate_specialized_prompt()

        config = ModelConfig(
            name=self.name,
            description=self.description,
            base_model=self.base_model,
            system_prompt=system_prompt_final,
            context_files=list(self.context_files),
            context_content=self.context_content,
            enabled_skills=list(self.enabled_skills),
            rules=list(self.rules),
            temperature=self.temperature,
            max_tokens=self.max_tokens,
        )

        model_registry.register(config)
        return config

    def export(self, path: str) -> None:
        """Exporta o modelo para um arquivo JSON."""
        config = self.build()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        config.save_to_file(Path(path))

    @classmethod
    def import_from(cls, path: str) -> ModelConfig:
        """Importa um modelo de um arquivo JSON."""
        config = ModelConfig.load_from_file(Path(path))
        model_registry.register(config)
        return config


def list_available_base_models() -> List[str]:
    """Retorna modelos base disponíveis (seria preenchido pela API)."""
    return [
        "llama3.2:1b",
        "qwen4:35b-a3b",
        "qwen4:35b-a3b-maxctx",
        "qwen4:35b-a3b-maxctx-omb-64k",
    ]
