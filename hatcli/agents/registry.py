"""Registro global de agentes."""

from __future__ import annotations

from typing import Any, Callable, Optional

from .base import Agent, AgentResult


class AgentRegistry:
    def __init__(self) -> None:
        self._agents: dict[str, Agent] = {}

    def register(self, name: str, description: str, system_prompt: str,
                 fn: Optional[Callable[[str], Any]] = None) -> None:
        self._agents[name] = Agent(name, description, system_prompt, fn)

    def get(self, name: str) -> Agent | None:
        return self._agents.get(name)

    def list(self) -> list[Agent]:
        return list(self._agents.values())

    def run(self, name: str, message: str) -> AgentResult:
        agent = self.get(name)
        if not agent:
            return AgentResult(ok=False, output="", error=f"Agente não encontrado: {name}")
        return agent.run(message)


agent_registry = AgentRegistry()
