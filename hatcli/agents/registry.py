"""Registro global de agentes."""

from __future__ import annotations

import re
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

    def search(self, query: str, limit: int = 8) -> list[Agent]:
        words = [w for w in re.findall(r"\w+", query.lower()) if len(w) > 2]
        scored = []
        for agent in self._agents.values():
            if agent.fn is not None:
                continue  # só agentes de prompt servem de especialista
            name, desc = agent.name.lower(), (agent.description or "").lower()
            score = sum(3 for w in words if w in name) + sum(1 for w in words if w in desc)
            if score:
                scored.append((score, agent))
        scored.sort(key=lambda item: (-item[0], item[1].name))
        return [a for _, a in scored[:limit]]

    def run(self, name: str, message: str) -> AgentResult:
        agent = self.get(name)
        if not agent:
            return AgentResult(ok=False, output="", error=f"Agente não encontrado: {name}")
        return agent.run(message)


agent_registry = AgentRegistry()
