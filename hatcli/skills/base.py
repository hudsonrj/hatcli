"""Classe base para Skills da hatcli."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class SkillResult:
    ok: bool
    output: str
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class Skill:
    """Uma skill é uma capacidade especializada que a hatcli pode executar.

    Cada skill tem:
      - name: identificador único
      - description: o que ela faz
      - fn: callable que recebe *args, **kwargs e retorna SkillResult ou str
    """

    def __init__(self, name: str, description: str, fn: Callable) -> None:
        self.name = name
        self.description = description
        self.fn = fn

    def run(self, *args, **kwargs) -> SkillResult:
        try:
            result = self.fn(*args, **kwargs)
            if isinstance(result, SkillResult):
                return result
            if isinstance(result, str):
                return SkillResult(ok=True, output=result)
            return SkillResult(ok=True, output=str(result))
        except Exception as exc:  # pragma: no cover
            return SkillResult(ok=False, output="", error=str(exc))
