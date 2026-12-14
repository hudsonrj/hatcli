"""Ollama local e api.hatkg.com (Bearer)."""

from __future__ import annotations

import json
import uuid

from .provider import BaseProvider, LLMMessage, LLMResponse, ProviderError, parse_arguments


class OllamaProvider(BaseProvider):
    def __init__(self, config) -> None:
        super().__init__(config)
        self.base_url = config.ollama_base_url.rstrip("/")

    def _headers(self) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.config.hatcli_api_key:
            headers["Authorization"] = f"Bearer {self.config.hatcli_api_key}"
        return headers

    @staticmethod
    def _message(m: LLMMessage) -> dict:
        out: dict = {"role": m.role, "content": m.content or ""}
        if m.tool_calls:
            out["tool_calls"] = [
                {"function": {"name": c["name"], "arguments": parse_arguments(c.get("arguments"))}}
                for c in m.tool_calls
            ]
        if m.role == "tool" and m.name:
            out["tool_name"] = m.name
        return out

    def chat(self, messages, tools=None, on_text=None, on_thinking=None) -> LLMResponse:
        payload: dict = {
            "model": self.model,
            "messages": [self._message(m) for m in messages],
            "stream": True,
            "options": {
                "num_predict": self.max_tokens,
                "temperature": self.temperature,
            },
        }
        # modelos "maxctx" já vêm com a janela definida; mudá-la força recarga no servidor
        if "maxctx" not in self.model:
            payload["options"]["num_ctx"] = self.config.num_ctx
        if tools:
            payload["tools"] = [
                {
                    "type": "function",
                    "function": {"name": t.name, "description": t.description, "parameters": t.parameters},
                }
                for t in tools
            ]

        parts: list[str] = []
        calls: list[dict] = []
        usage: dict = {}
        with self._stream(f"{self.base_url}/api/chat", self._headers(), payload) as lines:
            for line in lines:
                if not line.strip():
                    continue
                data = json.loads(line)
                if data.get("error"):
                    raise ProviderError(str(data["error"]))
                message = data.get("message") or {}
                if message.get("thinking") and on_thinking:
                    on_thinking(message["thinking"])
                if message.get("content"):
                    parts.append(message["content"])
                    if on_text:
                        on_text(message["content"])
                for tc in message.get("tool_calls") or []:
                    function = tc.get("function") or {}
                    calls.append(
                        {
                            "id": tc.get("id") or f"call_{uuid.uuid4().hex[:8]}",
                            "name": function.get("name", ""),
                            "arguments": parse_arguments(function.get("arguments")),
                        }
                    )
                if data.get("done"):
                    usage = {"input": data.get("prompt_eval_count", 0), "output": data.get("eval_count", 0)}
        return LLMResponse("".join(parts), calls, usage)

    def list_models(self) -> list[str]:
        data = self._get_json(f"{self.base_url}/api/tags", self._headers())
        return sorted(m.get("name", "") for m in data.get("models", []))
