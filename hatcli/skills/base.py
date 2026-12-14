"""Classe base para Skills."""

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
    """Capacidade especializada.

    safe:   não altera nada; roda sem pedir confirmação quando o LLM a chama.
    prompt: o resultado é uma instrução que o LLM deve seguir (superpowers).
    hidden: apelido mantido por compatibilidade, fora das listagens.
    """

    def __init__(self, name: str, description: str, fn: Callable,
                 safe: bool = False, prompt: bool = False, hidden: bool = False) -> None:
        self.name = name
        self.description = description
        self.fn = fn
        self.safe = safe
        self.prompt = prompt
        self.hidden = hidden

    def run(self, *args, **kwargs) -> SkillResult:
        try:
            result = self.fn(*args, **kwargs)
        except Exception as exc:
            return SkillResult(ok=False, output="", error=str(exc))
        if isinstance(result, SkillResult):
            return result
        return SkillResult(ok=True, output=str(result))
