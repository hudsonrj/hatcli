"""Registro global de skills."""

from __future__ import annotations

from typing import Callable

from .base import Skill, SkillResult


class SkillRegistry:
    def __init__(self) -> None:
        self._skills: dict[str, Skill] = {}

    def register(self, name: str, description: str, fn: Callable) -> None:
        self._skills[name] = Skill(name, description, fn)

    def get(self, name: str) -> Skill | None:
        return self._skills.get(name)

    def list(self) -> list[Skill]:
        return list(self._skills.values())

    def run(self, name: str, *args, **kwargs) -> SkillResult:
        skill = self.get(name)
        if not skill:
            return SkillResult(ok=False, output="", error=f"Skill não encontrada: {name}")
        return skill.run(*args, **kwargs)

    def to_tool_defs(self) -> list[dict]:
        """Converte skills registradas em definições de tool para o provedor LLM."""
        defs = []
        for skill in self.list():
            defs.append({
                "name": f"skill_{skill.name}",
                "description": skill.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "args": {"type": "string", "description": "Argumentos texto para a skill"},
                    },
                    "required": ["args"],
                },
            })
        return defs

    def run_tool(self, name: str, arguments: dict) -> str:
        """Executa uma skill exposta como tool (via LLM function calling)."""
        real_name = name[len("skill_"):] if name.startswith("skill_") else name
        skill_args = arguments.get("args", "")
        result = self.run(real_name, skill_args)
        if result.ok:
            return result.output
        return f"ERRO na skill '{real_name}': {result.error or 'erro desconhecido'}"


# Instância global
skill_registry = SkillRegistry()
