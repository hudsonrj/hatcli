"""Classe base para Agentes."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class AgentResult:
    ok: bool
    output: str
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class Agent:
    """Assistente especializado.

    Sem `fn`, o agente roda no LLM usando seu system_prompt.
    Com `fn` (plugins), a função responde diretamente.
    """

    def __init__(self, name: str, description: str, system_prompt: str,
                 fn: Optional[Callable[[str], Any]] = None) -> None:
        self.name = name
        self.description = description
        self.system_prompt = system_prompt
        self.fn = fn

    def run(self, message: str) -> AgentResult:
        if self.fn is None:
            return AgentResult(ok=False, output="", error=f"O agente '{self.name}' precisa de um LLM.")
        try:
            result = self.fn(message)
        except Exception as exc:
            return AgentResult(ok=False, output="", error=str(exc))
        if isinstance(result, AgentResult):
            return result
        return AgentResult(ok=True, output=str(result))
