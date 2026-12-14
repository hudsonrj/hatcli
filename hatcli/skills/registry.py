"""Registro global de skills."""

from __future__ import annotations

from typing import Callable

from .base import Skill, SkillResult


class SkillRegistry:
    def __init__(self) -> None:
        self._skills: dict[str, Skill] = {}

    def register(self, name: str, description: str, fn: Callable, **flags) -> None:
        self._skills[name] = Skill(name, description, fn, **flags)

    def get(self, name: str) -> Skill | None:
        return self._skills.get(name)

    def list(self, include_hidden: bool = False) -> list[Skill]:
        return [s for s in self._skills.values() if include_hidden or not s.hidden]

    def run(self, name: str, *args, **kwargs) -> SkillResult:
        skill = self.get(name)
        if not skill:
            return SkillResult(ok=False, output="", error=f"Skill não encontrada: {name}")
        return skill.run(*args, **kwargs)

    def to_tool_defs(self, names: list[str] | None = None) -> list[dict]:
        """Definições de tool para o LLM (todas as visíveis ou só `names`)."""
        skills = self.list() if names is None else [s for n in names if (s := self.get(n))]
        return [
            {
                "name": f"skill_{s.name}",
                "description": s.description,
                "parameters": {
                    "type": "object",
                    "properties": {"args": {"type": "string", "description": "Argumentos em texto"}},
                    "required": ["args"],
                },
            }
            for s in skills
        ]

    def run_tool(self, name: str, arguments: dict) -> str:
        real = name.removeprefix("skill_")
        result = self.run(real, str(arguments.get("args", "")))
        if result.ok:
            return result.output
        return f"ERRO na skill '{real}': {result.error or 'erro desconhecido'}"


skill_registry = SkillRegistry()
