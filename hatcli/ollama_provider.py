"""Provedor Ollama compatível com api.hatkg.com e Ollama local."""

from __future__ import annotations

import httpx

from .config import HatConfig
from .provider import BaseProvider, LLMMessage, LLMResponse, LLMTool


class OllamaProvider(BaseProvider):
    def __init__(self, config: HatConfig) -> None:
        super().__init__(config)
        self.base_url = config.ollama_base_url.rstrip("/")
        self.model = config.ollama_model
        self.api_key = config.hatcli_api_key
        self._tool_counter = 0

    def _headers(self) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _next_tool_id(self) -> str:
        self._tool_counter += 1
        return f"call_{self._tool_counter}"

    def chat(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        tool_choice: str = "auto",
    ) -> LLMResponse:
        payload: dict = {
            "model": self.model,
            "messages": [
                {"role": m.role, "content": m.content} for m in messages
            ],
            "stream": False,
            "options": {
                "num_predict": self.config.max_tokens,
                "temperature": self.config.temperature,
            },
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

        with httpx.Client(timeout=180.0) as client:
            resp = client.post(
                f"{self.base_url}/api/chat",
                headers=self._headers(),
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()

        message = data.get("message", {})
        content = message.get("content") or ""
        tool_calls = message.get("tool_calls") or []

        return LLMResponse(
            content=content,
            tool_calls=[
                {
                    "id": tc.get("id") or self._next_tool_id(),
                    "name": tc.get("function", {}).get("name", ""),
                    "arguments": tc.get("function", {}).get("arguments", {}),
                }
                for tc in tool_calls
            ],
            raw=data,
        )
