"""Interface base para provedores de LLM, com streaming."""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Callable, Iterator, Optional

import httpx

OnText = Optional[Callable[[str], None]]


@dataclass
class LLMMessage:
    role: str  # "system" | "user" | "assistant" | "tool"
    content: str
    tool_calls: list[dict] = field(default_factory=list)  # {id, name, arguments: dict}
    tool_call_id: Optional[str] = None
    name: Optional[str] = None  # nome da ferramenta (role == "tool")


@dataclass
class LLMTool:
    name: str
    description: str
    parameters: dict


@dataclass
class LLMResponse:
    content: str
    tool_calls: list[dict] = field(default_factory=list)
    usage: dict = field(default_factory=dict)  # {"input": n, "output": n}


class ProviderError(RuntimeError):
    """Erro já traduzido para uma mensagem que o usuário entende."""


def parse_arguments(raw) -> dict:
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        return {"args": str(raw)}
    return value if isinstance(value, dict) else {"args": value}


class BaseProvider(ABC):
    def __init__(self, config) -> None:
        self.config = config
        self.model = config.model
        self.temperature = config.temperature
        self.max_tokens = config.max_tokens

    @abstractmethod
    def chat(
        self,
        messages: list[LLMMessage],
        tools: list[LLMTool] | None = None,
        on_text: OnText = None,
        on_thinking: OnText = None,
    ) -> LLMResponse:
        """Envia a conversa; chama on_text a cada pedaço de texto recebido."""

    def list_models(self) -> list[str]:
        return []

    def build_tools(self, tool_defs: list[dict]) -> list[LLMTool]:
        return [
            LLMTool(
                name=t["name"],
                description=t.get("description", ""),
                parameters=t.get("parameters", {"type": "object", "properties": {}}),
            )
            for t in tool_defs
        ]

    # ---------------------------------------------------------------- HTTP
    @contextmanager
    def _stream(self, url: str, headers: dict, payload: dict) -> Iterator[Iterator[str]]:
        timeout = httpx.Timeout(self.config.timeout, connect=30.0)
        try:
            with httpx.Client(timeout=timeout) as client:
                with client.stream("POST", url, headers=headers, json=payload) as resp:
                    if resp.status_code >= 400:
                        resp.read()
                        raise ProviderError(self._explain(resp.status_code, resp.text))
                    yield resp.iter_lines()
        except httpx.ConnectError as exc:
            raise ProviderError(f"Não consegui conectar em {url}: {exc}") from exc
        except httpx.TimeoutException as exc:
            raise ProviderError(
                f"O modelo '{self.model}' não respondeu a tempo. Tente um modelo menor "
                "(/model) ou aumente HATCLI_TIMEOUT."
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(f"Falha de rede: {exc}") from exc

    def _get_json(self, url: str, headers: dict) -> dict:
        try:
            resp = httpx.get(url, headers=headers, timeout=15.0)
        except httpx.HTTPError as exc:
            raise ProviderError(f"Não consegui conectar em {url}: {exc}") from exc
        if resp.status_code >= 400:
            raise ProviderError(self._explain(resp.status_code, resp.text))
        return resp.json()

    def _explain(self, status: int, body: str) -> str:
        hints = {
            401: "chave de API recusada. Rode 'hatcli setup' para atualizar.",
            403: "acesso negado para essa chave.",
            404: f"modelo '{self.model}' ou endereço não encontrado.",
            429: "limite de requisições atingido, tente novamente em instantes.",
        }
        detail = body.strip().replace("\n", " ")[:300]
        return f"Erro {status}: {hints.get(status, 'o provedor recusou a requisição.')} {detail}".strip()

    @staticmethod
    def _sse(lines: Iterator[str]) -> Iterator[dict]:
        for line in lines:
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                return
            try:
                yield json.loads(data)
            except ValueError:
                continue


def get_provider(config) -> BaseProvider:
    name = config.provider.lower()
    if name == "openai":
        from .openai_provider import OpenAIProvider

        return OpenAIProvider(config)
    if name == "anthropic":
        from .anthropic_provider import AnthropicProvider

        return AnthropicProvider(config)
    if name == "grok":
        from .grok_provider import GrokProvider

        return GrokProvider(config)
    if name == "claude-cli":
        from .cli_provider import ClaudeCliProvider

        return ClaudeCliProvider(config)
    if name == "codex-cli":
        from .cli_provider import CodexCliProvider

        return CodexCliProvider(config)
    if name in ("ollama", "hatkg"):
        from .ollama_provider import OllamaProvider

        return OllamaProvider(config)
    raise ProviderError(f"Provedor não suportado: {name}")


_FENCE = re.compile(r"^```[a-zA-Z]*\s*(.*?)\s*```$", re.S)
_TAGS = re.compile(r"^<(tool_call|function_call|tool)>\s*(.*?)\s*</\1>$", re.S)


def recover_text_calls(content: str, names: set[str]) -> list[dict]:
    """Modelos pequenos às vezes escrevem a chamada de ferramenta como JSON no texto
    em vez de usar o mecanismo de ferramentas. Se a resposta INTEIRA for isso, converte."""
    text = (content or "").strip()
    for pattern, group in ((_FENCE, 1), (_TAGS, 2)):
        if match := pattern.match(text):
            text = match.group(group).strip()
    if not text or text[0] not in "{[":
        return []
    try:
        value = json.loads(text)
    except ValueError:
        return []
    items = value if isinstance(value, list) else [value]
    calls = []
    for n, item in enumerate(items):
        if not isinstance(item, dict):
            return []
        if isinstance(item.get("function"), dict):  # formato OpenAI
            item = item["function"]
        name = item.get("name") or item.get("tool")
        args = next((item[k] for k in ("arguments", "parameters", "input", "args") if k in item), {})
        if isinstance(args, str):
            args = parse_arguments(args)
        if name not in names or not isinstance(args, dict):
            return []
        calls.append({"id": f"text-{n}", "name": name, "arguments": args})
    return calls
