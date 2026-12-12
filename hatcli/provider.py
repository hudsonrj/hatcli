"""Interface base para provedores de modelo LLM."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class LLMMessage:
    role: str  # "system" | "user" | "assistant" | "tool"
    content: str
    tool_calls: list[dict] = field(default_factory=list)
    tool_call_id: Optional[str] = None


@dataclass
class LLMTool:
    name: str
    description: str
    parameters: dict


@dataclass
class LLMResponse:
    content: str
    tool_calls: list[dict] = field(default_factory=list)
    raw: dict = field(default_factory=dict)


class BaseProvider(ABC):
    """Todo provedor deve implementar `chat`."""

    def __init__(self, config) -> None:
        self.config = config

    @abstractmethod
    def chat(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:
        raise NotImplementedError

    def build_tools(self, tool_defs: list[dict]) -> list[LLMTool]:
        """Converte dicionários de ferramentas em LLMTool."""
        return [
            LLMTool(
                name=t["name"],
                description=t.get("description", ""),
                parameters=t.get("parameters", {"type": "object", "properties": {}}),
            )
            for t in tool_defs
        ]


def get_provider(config) -> BaseProvider:
    name = config.provider.lower()
    if name == "openai":
        from .openai_provider import OpenAIProvider

        return OpenAIProvider(config)
    if name == "anthropic":
        from .anthropic_provider import AnthropicProvider

        return AnthropicProvider(config)
    if name == "ollama":
        from .ollama_provider import OllamaProvider

        return OllamaProvider(config)
    raise ValueError(f"Provedor não suportado: {name}")
