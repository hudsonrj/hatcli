"""Provedor compatível com a API da OpenAI (e OpenAI-compatible, ex. Groq, Together)."""

from __future__ import annotations

import httpx

from .config import HatConfig
from .provider import BaseProvider, LLMMessage, LLMResponse, LLMTool


class OpenAIProvider(BaseProvider):
    def __init__(self, config: HatConfig) -> None:
        super().__init__(config)
        self.api_key = config.openai_api_key
        self.base_url = "https://api.openai.com/v1"

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def chat(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:
        payload: dict = {
            "model": self.config.model,
            "messages": [m.__dict__ for m in messages],
            "max_tokens": self.config.max_tokens,
            "temperature": self.config.temperature,
        }
        if tools:
            payload["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.parameters,
                    },
                }
                for t in tools
            ]
            payload["tool_choice"] = tool_choice

        with httpx.Client(timeout=120.0) as client:
            resp = client.post(f"{self.base_url}/chat/completions", headers=self._headers(), json=payload)
            resp.raise_for_status()
            data = resp.json()

        choice = data["choices"][0]
        message = choice.get("message", {})
        content = message.get("content") or ""
        tool_calls = message.get("tool_calls") or []

        return LLMResponse(
            content=content,
            tool_calls=[
                {
                    "id": tc.get("id"),
                    "name": tc.get("function", {}).get("name"),
                    "arguments": tc.get("function", {}).get("arguments", "{}"),
                }
                for tc in tool_calls
            ],
            raw=data,
        )
