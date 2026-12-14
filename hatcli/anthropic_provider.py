"""Claude (API Messages da Anthropic)."""

from __future__ import annotations

from .provider import BaseProvider, LLMMessage, LLMResponse, ProviderError, parse_arguments


class AnthropicProvider(BaseProvider):
    base_url = "https://api.anthropic.com/v1"

    def _headers(self) -> dict:
        return {
            "x-api-key": self.config.anthropic_api_key or "",
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _convert(messages: list[LLMMessage]) -> tuple[str, list[dict]]:
        system: list[str] = []
        out: list[dict] = []
        for m in messages:
            if m.role == "system":
                system.append(m.content)
                continue
            if m.role == "tool":
                role = "user"
                blocks = [{"type": "tool_result", "tool_use_id": m.tool_call_id, "content": m.content}]
            else:
                role = m.role
                blocks = [{"type": "text", "text": m.content}] if m.content else []
                blocks += [
                    {
                        "type": "tool_use",
                        "id": c["id"],
                        "name": c["name"],
                        "input": parse_arguments(c.get("arguments")),
                    }
                    for c in m.tool_calls
                ]
            if not blocks:
                continue
            # a API exige papéis alternados: resultados de ferramentas vão juntos
            if out and out[-1]["role"] == role:
                out[-1]["content"].extend(blocks)
            else:
                out.append({"role": role, "content": blocks})
        return "\n\n".join(system), out

    def chat(self, messages, tools=None, on_text=None, on_thinking=None) -> LLMResponse:
        system, converted = self._convert(messages)
        # temperature fica de fora: modelos atuais da Anthropic podem recusá-la
        payload: dict = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": converted,
            "stream": True,
        }
        if system:
            payload["system"] = system
        if tools:
            payload["tools"] = [
                {"name": t.name, "description": t.description, "input_schema": t.parameters} for t in tools
            ]

        parts: list[str] = []
        blocks: dict[int, dict] = {}
        usage = {"input": 0, "output": 0}
        with self._stream(f"{self.base_url}/messages", self._headers(), payload) as lines:
            for event in self._sse(lines):
                kind = event.get("type")
                if kind == "error":
                    raise ProviderError((event.get("error") or {}).get("message", "erro da Anthropic"))
                if kind == "message_start":
                    usage["input"] = ((event.get("message") or {}).get("usage") or {}).get("input_tokens", 0)
                elif kind == "content_block_start" and event["content_block"].get("type") == "tool_use":
                    block = event["content_block"]
                    blocks[event["index"]] = {"id": block["id"], "name": block["name"], "arguments": ""}
                elif kind == "content_block_delta":
                    delta = event.get("delta") or {}
                    if delta.get("type") == "text_delta":
                        parts.append(delta["text"])
                        if on_text:
                            on_text(delta["text"])
                    elif delta.get("type") == "input_json_delta":
                        blocks[event["index"]]["arguments"] += delta.get("partial_json", "")
                elif kind == "message_delta":
                    usage["output"] = (event.get("usage") or {}).get("output_tokens", 0)
        tool_calls = [
            {**b, "arguments": parse_arguments(b["arguments"])} for _, b in sorted(blocks.items())
        ]
        return LLMResponse("".join(parts), tool_calls, usage)

    def list_models(self) -> list[str]:
        data = self._get_json(f"{self.base_url}/models", self._headers())
        return sorted(m.get("id", "") for m in data.get("data", []))
