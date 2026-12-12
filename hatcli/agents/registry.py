"""Registro global de agentes."""

from __future__ import annotations

from typing import Callable

from .base import Agent, AgentResult


class AgentRegistry:
    def __init__(self) -> None:
        self._agents: dict[str, Agent] = {}

    def register(
        self,
        name: str,
        description: str,
        system_prompt: str,
        fn: Callable[[str], Any],
    ) -> None:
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


# Instância global
agent_registry = AgentRegistry()
