"""Agentes da hatcli. Importar este pacote registra os nativos."""

from .base import Agent, AgentResult
from .registry import AgentRegistry, agent_registry

from . import builtin  # noqa: F401,E402
from . import custom  # noqa: F401,E402

__all__ = ["Agent", "AgentResult", "AgentRegistry", "agent_registry"]
