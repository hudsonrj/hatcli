"""OpenAI e APIs compatíveis (Groq, Together...) via OPENAI_BASE_URL."""

from __future__ import annotations

import json

from .provider import BaseProvider, LLMMessage, LLMResponse, parse_arguments


class OpenAIProvider(BaseProvider):
    def __init__(self, config) -> None:
        super().__init__(config)
        self.base_url = config.openai_base_url.rstrip("/")

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.config.openai_api_key}",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _message(m: LLMMessage) -> dict:
        out: dict = {"role": m.role, "content": m.content or ""}
        if m.tool_calls:
            out["tool_calls"] = [
                {
                    "id": c["id"],
                    "type": "function",
                    "function": {
                        "name": c["name"],
                        "arguments": json.dumps(parse_arguments(c.get("arguments")), ensure_ascii=False),
                    },
                }
                for c in m.tool_calls
            ]
        if m.role == "tool":
            out["tool_call_id"] = m.tool_call_id
        return out

    def chat(self, messages, tools=None, on_text=None, on_thinking=None) -> LLMResponse:
        payload: dict = {
            "model": self.model,
            "messages": [self._message(m) for m in messages],
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "stream": True,
        }
        if tools:
            payload["tools"] = [
                {
                    "type": "function",
                    "function": {"name": t.name, "description": t.description, "parameters": t.parameters},
                }
                for t in tools
            ]

        parts: list[str] = []
        calls: dict[int, dict] = {}
        usage: dict = {}
        with self._stream(f"{self.base_url}/chat/completions", self._headers(), payload) as lines:
            for data in self._sse(lines):
                if data.get("usage"):
                    usage = {
                        "input": data["usage"].get("prompt_tokens", 0),
                        "output": data["usage"].get("completion_tokens", 0),
                    }
                for choice in data.get("choices") or []:
                    delta = choice.get("delta") or {}
                    if delta.get("content"):
                        parts.append(delta["content"])
                        if on_text:
                            on_text(delta["content"])
                    for tc in delta.get("tool_calls") or []:
                        slot = calls.setdefault(tc.get("index", 0), {"id": "", "name": "", "arguments": ""})
                        function = tc.get("function") or {}
                        slot["id"] = tc.get("id") or slot["id"]
                        slot["name"] += function.get("name") or ""
                        slot["arguments"] += function.get("arguments") or ""
        tool_calls = [
            {**c, "arguments": parse_arguments(c["arguments"])} for _, c in sorted(calls.items())
        ]
        return LLMResponse("".join(parts), tool_calls, usage)

    def list_models(self) -> list[str]:
        data = self._get_json(f"{self.base_url}/models", self._headers())
        return sorted(m.get("id", "") for m in data.get("data", []))
