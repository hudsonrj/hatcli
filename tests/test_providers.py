"""Os três formatos de API contra um servidor HTTP local."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from hatcli.config import HatConfig
from hatcli.provider import LLMMessage, LLMTool, ProviderError, get_provider

HISTORY = [
    LLMMessage("system", "s"),
    LLMMessage("user", "u"),
    LLMMessage("assistant", "", [{"id": "c1", "name": "read_file", "arguments": {"path": "a"}}]),
    LLMMessage("tool", "saida", tool_call_id="c1", name="read_file"),
]
TOOLS = [LLMTool("read_file", "d", {"type": "object", "properties": {}})]


def sse(*events):
    return "".join(f"data: {json.dumps(e)}\n\n" for e in events)


BODIES = {
    "/api/chat": "\n".join(json.dumps(x) for x in (
        {"message": {"content": "Ol"}},
        {"message": {"content": "á", "tool_calls": [{"function": {"name": "read_file", "arguments": {"path": "b"}}}]}},
        {"done": True, "prompt_eval_count": 3, "eval_count": 2},
    )),
    "/chat/completions": sse(
        {"choices": [{"delta": {"content": "Ol"}}]},
        {"choices": [{"delta": {"content": "á", "tool_calls": [{"index": 0, "id": "x", "function": {"name": "read_file", "arguments": '{"pa'}}]}}]},
        {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": 'th": "b"}'}}]}}]},
    ),
    "/messages": sse(
        {"type": "message_start", "message": {"usage": {"input_tokens": 3}}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "Olá"}},
        {"type": "content_block_start", "index": 1, "content_block": {"type": "tool_use", "id": "x", "name": "read_file"}},
        {"type": "content_block_delta", "index": 1, "delta": {"type": "input_json_delta", "partial_json": '{"path": "b"}'}},
    ),
}


@pytest.fixture
def server():
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            status = 401 if self.headers.get("Authorization") == "Bearer errada" else 200
            body = BODIES[self.path].encode() if status == 200 else b"nao"
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}", seen
    httpd.shutdown()


def provider_for(name, url):
    config = HatConfig(provider=name, model="m", ollama_base_url=url, openai_base_url=url,
                       openai_api_key="k", anthropic_api_key="k", hatcli_api_key="k")
    provider = get_provider(config)
    if name == "anthropic":
        provider.base_url = url
    return provider


@pytest.mark.parametrize("name", ["ollama", "openai", "anthropic"])
def test_stream_and_tools(server, name):
    url, seen = server
    chunks = []
    response = provider_for(name, url).chat(HISTORY, TOOLS, on_text=chunks.append)
    assert "".join(chunks) == response.content == "Olá"
    assert response.tool_calls[0]["name"] == "read_file"
    assert response.tool_calls[0]["arguments"] == {"path": "b"}
    sent = seen[0]["messages"]
    if name == "openai":
        assert sent[2]["tool_calls"][0]["function"]["arguments"] == '{"path": "a"}'
        assert sent[3]["tool_call_id"] == "c1" and "name" not in sent[1]
    elif name == "anthropic":
        assert sent[1]["content"][0]["type"] == "tool_use"
        assert sent[2]["content"][0]["type"] == "tool_result"
    else:
        assert sent[2]["tool_calls"][0]["function"]["arguments"] == {"path": "a"}


def test_bad_key_is_explained(server):
    url, _ = server
    provider = provider_for("ollama", url)
    provider.config.hatcli_api_key = "errada"
    with pytest.raises(ProviderError, match="chave de API recusada"):
        provider.chat(HISTORY)
