import os

import pytest

from hatcli.provider import BaseProvider, LLMResponse


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Cada teste usa uma pasta e um HATCLI_HOME próprios."""
    from hatcli.config import CONFIG
    from hatcli.models import rag

    monkeypatch.setenv("HATCLI_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("HATCLI_SESSIONS_DIR", raising=False)
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    monkeypatch.setattr(CONFIG, "provider", "ollama")
    monkeypatch.setattr(CONFIG, "model", "teste")
    monkeypatch.setattr(CONFIG, "hatcli_api_key", "chave-de-teste")
    monkeypatch.setattr(CONFIG, "system_prompt", None)
    rag._rag_instances.clear()
    return work


class Fake(BaseProvider):
    """Devolve as respostas na ordem; guarda o que recebeu."""

    def __init__(self, *responses):
        from hatcli.config import CONFIG

        super().__init__(CONFIG)
        self.responses = list(responses)
        self.calls = []

    def chat(self, messages, tools=None, on_text=None, on_thinking=None):
        self.calls.append((list(messages), [t.name for t in tools or []]))
        response = self.responses.pop(0) if self.responses else LLMResponse("fim")
        if isinstance(response, str):
            response = LLMResponse(response)
        if response.content and on_text:
            on_text(response.content)
        return response

    def list_models(self):
        return ["teste", "outro"]


def tool_call(_name, **arguments):
    return LLMResponse("", [{"id": "c1", "name": _name, "arguments": arguments}])
