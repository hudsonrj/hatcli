"""Classe base para Agentes da hatcli."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class AgentResult:
    ok: bool
    output: str
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class Agent:
    """Um agente é um assistente especializado com:

      - name: identificador único
      - description: o que ele faz
      - system_prompt: instruções de sistema que definem o comportamento
      - fn: callable que recebe a mensagem do usuário e retorna AgentResult ou str
    """

    def __init__(
        self,
        name: str,
        description: str,
        system_prompt: str,
        fn: Callable[[str], Any],
    ) -> None:
        self.name = name
        self.description = description
        self.system_prompt = system_prompt
        self.fn = fn

    def run(self, message: str) -> AgentResult:
        try:
            result = self.fn(message)
            if isinstance(result, AgentResult):
                return result
            if isinstance(result, str):
                return AgentResult(ok=True, output=result)
            return AgentResult(ok=True, output=str(result))
        except Exception as exc:  # pragma: no cover
            return AgentResult(ok=False, output="", error=str(exc))
