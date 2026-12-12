"""Provedor da Anthropic (Claude)."""

from __future__ import annotations

import httpx

from .config import HatConfig
from .provider import BaseProvider, LLMMessage, LLMResponse, LLMTool


class AnthropicProvider(BaseProvider):
    def __init__(self, config: HatConfig) -> None:
        super().__init__(config)
        self.api_key = config.anthropic_api_key
        self.base_url = "https://api.anthropic.com/v1"

    def _headers(self) -> dict:
        return {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

    def _to_anthropic_messages(self, messages: list[LLMMessage]) -> tuple[str | None, list[dict]]:
        system = None
        out: list[dict] = []
        for m in messages:
            if m.role == "system":
                system = m.content
                continue
            role = "assistant" if m.role == "assistant" else "user"
            content = m.content
            out.append({"role": role, "content": content})
        return system, out

    def chat(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:
        system, msgs = self._to_anthropic_messages(messages)
        payload: dict = {
            "model": self.config.model,
            "max_tokens": self.config.max_tokens,
            "temperature": self.config.temperature,
            "messages": msgs,
        }
        if system:
            payload["system"] = system
        if tools:
            payload["tools"] = [
                {
                    "name": t.name,
                    "description": t.description,
                    "input_schema": t.parameters,
                }
                for t in tools
            ]
            payload["tool_choice"] = {"type": "auto"} if tool_choice == "auto" else {"type": "tool", "name": tool_choice}

        with httpx.Client(timeout=120.0) as client:
            resp = client.post(f"{self.base_url}/messages", headers=self._headers(), json=payload)
            resp.raise_for_status()
            data = resp.json()

        content_parts = []
        tool_calls = []
        for block in data.get("content", []):
            if block.get("type") == "text":
                content_parts.append(block.get("text", ""))
            elif block.get("type") == "tool_use":
                tool_calls.append(
                    {
                        "id": block.get("id"),
                        "name": block.get("name"),
                        "arguments": block.get("input", {}),
                    }
                )

        return LLMResponse(
            content="".join(content_parts),
            tool_calls=tool_calls,
            raw=data,
        )
