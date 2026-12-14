"""Assinaturas (Claude, ChatGPT) usando o CLI oficial que o usuário já instalou e logou.

A hatcli não lê nem copia o login: ela só executa `claude -p` / `codex exec` como
processo filho.

Claude com ferramentas: as ferramentas da hatcli são apresentadas ao `claude` por um
servidor MCP que só as descreve (claude_bridge.py). Quando o Claude decide chamar uma,
a chamada aparece no stream; a hatcli encerra o `claude` ali e devolve a chamada ao
motor, que pede permissão, executa e manda o resultado na próxima rodada, como faz
com qualquer outro provedor. Assim os modos plan/auto, as permissões e o desfazer
continuam valendo. O `claude` nunca executa nada sozinho: as ferramentas nativas dele
ficam desligadas (--tools "").

O Codex continua em modo conversa (sem as ferramentas da hatcli).
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from .provider import BaseProvider, LLMResponse, ProviderError

SYSTEM_LIMIT = 100_000
IDLE_LIMIT = int(os.getenv("HATCLI_IDLE_TIMEOUT", "120") or 120)  # sem nenhum evento do CLI: travou
START_LIMIT = int(os.getenv("HATCLI_START_TIMEOUT", "45") or 45)  # o 1º evento chega em segundos


class _Stalled(ProviderError):
    """O processo do CLI parou de emitir eventos."""
TOOL_RESULT_LIMIT = 20_000
MCP_PREFIX = "mcp__hatcli__"
BRIDGE = Path(__file__).with_name("claude_bridge.py")


def _transcript(messages) -> tuple[str, str]:
    system = "\n\n".join(m.content for m in messages if m.role == "system")
    lines = []
    for m in messages:
        if m.role == "user":
            lines.append(f"Usuário: {m.content}")
        elif m.role == "assistant":
            if m.content:
                lines.append(f"Assistente: {m.content}")
            for call in m.tool_calls:
                args = json.dumps(call.get("arguments") or {}, ensure_ascii=False)
                lines.append(f"Assistente chamou {call.get('name', '')}({args})")
        elif m.role == "tool":
            lines.append(f"Resultado de {m.name or 'ferramenta'}: {m.content[:TOOL_RESULT_LIMIT]}")
    return system[:SYSTEM_LIMIT], "\n\n".join(lines)[-SYSTEM_LIMIT:]


NO_TOOLS = ("\n\nIMPORTANTE: neste provedor você NÃO tem ferramentas (não lê arquivos nem roda comandos). "
            "Nunca escreva chamadas de ferramenta. Responda só com texto; se precisar de um arquivo, "
            "peça ao usuário para colar o conteúdo.")

WITH_TOOLS = ("\n\nFERRAMENTAS: você tem as ferramentas da hatcli (prefixo mcp__hatcli__). Use-as sempre que "
              "precisar ler, buscar, editar ou rodar algo; o usuário aprova cada uso. A conversa até aqui vem "
              "como texto: linhas 'Assistente chamou X(...)' são chamadas que você já fez e 'Resultado de X' "
              "são as respostas delas. Não repita uma chamada que já tem resultado.")


def _kill(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    try:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGTERM)  # leva junto o servidor MCP
        else:
            proc.terminate()
        proc.wait(timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        proc.kill()


class CliProvider(BaseProvider):
    binary = ""
    login_hint = ""
    models: tuple[str, ...] = ()

    def _command(self, system: str) -> tuple[list[str], str]:
        raise NotImplementedError

    def _env(self) -> dict:
        return dict(os.environ)

    def _exe(self) -> str:
        exe = shutil.which(self.binary)
        if not exe:
            raise ProviderError(f"O CLI '{self.binary}' não está instalado. {self.login_hint}")
        return exe

    def chat(self, messages, tools=None, on_text=None, on_thinking=None) -> LLMResponse:
        exe = self._exe()
        system, prompt = _transcript(messages)
        command, stdin = self._command(system)
        command[0] = exe
        stdin = stdin or prompt
        try:
            done = subprocess.run(command, input=stdin, capture_output=True, text=True, errors="replace",
                                  timeout=self.config.timeout, env=self._env())
        except subprocess.TimeoutExpired as exc:
            raise ProviderError(f"'{self.binary}' não respondeu a tempo.") from exc
        except OSError as exc:
            raise ProviderError(f"Não consegui executar '{self.binary}': {exc}") from exc
        text = done.stdout.strip()
        if done.returncode != 0 or not text:
            detail = (done.stderr or done.stdout).strip()[-300:]
            raise ProviderError(f"'{self.binary}' falhou ({done.returncode}). {self.login_hint} {detail}".strip())
        if on_text:
            on_text(text)
        return LLMResponse(text)

    def list_models(self) -> list[str]:
        return list(self.models)


class ClaudeCliProvider(CliProvider):
    binary = "claude"
    login_hint = "Instale o Claude Code e rode 'claude' para entrar com a sua assinatura."
    models = ("sonnet", "opus", "haiku")

    def _env(self) -> dict:
        env = super()._env()
        env.pop("ANTHROPIC_API_KEY", None)  # senão o CLI cobraria da API em vez da assinatura
        return env

    def _command(self, system: str):
        cmd = ["claude", "-p", "--output-format", "text", "--tools", "", "--model", self.model]
        cmd += ["--system-prompt", (system or "Você é um assistente de programação.") + NO_TOOLS]
        return cmd, ""

    def chat(self, messages, tools=None, on_text=None, on_thinking=None) -> LLMResponse:
        if not tools:
            return super().chat(messages, tools, on_text, on_thinking)
        exe = self._exe()
        system, prompt = _transcript(messages)
        system = (system or "Você é um assistente de programação.") + WITH_TOOLS
        with tempfile.TemporaryDirectory(prefix="hatcli-claude-") as tmp:
            defs = Path(tmp) / "tools.json"
            defs.write_text(json.dumps([
                {"name": t.name, "description": t.description, "parameters": t.parameters} for t in tools
            ], ensure_ascii=False), encoding="utf-8")
            mcp = Path(tmp) / "mcp.json"
            mcp.write_text(json.dumps({"mcpServers": {"hatcli": {
                "type": "stdio", "command": sys.executable, "args": ["-I", str(BRIDGE), str(defs)],
            }}}), encoding="utf-8")
            command = [exe, "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages",
                       "--tools", "", "--strict-mcp-config", "--mcp-config", str(mcp),
                       "--no-session-persistence", "--model", self.model, "--system-prompt", system]
            for attempt in (1, 2):  # um processo travado é reiniciado uma vez
                with open(Path(tmp) / f"stderr{attempt}.txt", "w+", encoding="utf-8", errors="replace") as err:
                    try:
                        return self._stream_tools(command, prompt, on_text, on_thinking, err)
                    except _Stalled:
                        if attempt == 2:
                            raise

    def _stream_tools(self, command, prompt, on_text, on_thinking, err) -> LLMResponse:
        try:
            proc = subprocess.Popen(
                command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err,
                text=True, encoding="utf-8", errors="replace", env=self._env(),
                start_new_session=(os.name == "posix"))
        except OSError as exc:
            raise ProviderError(f"Não consegui executar '{self.binary}': {exc}") from exc
        timed_out = threading.Event()
        stalled = threading.Event()
        started = time.monotonic()
        last = [started]
        got = [False]
        done = threading.Event()

        def watch() -> None:
            while not done.wait(2):
                now = time.monotonic()
                if now - started > self.config.timeout:
                    timed_out.set()
                    _kill(proc)
                    return
                if now - last[0] > (IDLE_LIMIT if got[0] else min(START_LIMIT, IDLE_LIMIT)):
                    stalled.set()
                    _kill(proc)
                    return

        timer = threading.Thread(target=watch, daemon=True)
        timer.start()
        text: list[str] = []
        calls: list[dict] = []
        usage: dict = {}
        streamed = False
        final = None
        try:
            proc.stdin.write(prompt)
            proc.stdin.close()
            for line in proc.stdout:
                last[0] = time.monotonic()
                got[0] = True
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                kind = event.get("type")
                if kind == "stream_event":
                    inner = event.get("event") or {}
                    delta = inner.get("delta") or {}
                    if inner.get("type") == "content_block_delta":
                        if delta.get("type") == "text_delta" and delta.get("text"):
                            streamed = True
                            text.append(delta["text"])
                            if on_text:
                                on_text(delta["text"])
                        elif delta.get("type") == "thinking_delta" and delta.get("thinking") and on_thinking:
                            on_thinking(delta["thinking"])
                    elif inner.get("type") == "message_delta" and inner.get("usage"):
                        usage = {"input": inner["usage"].get("input_tokens", 0),
                                 "output": inner["usage"].get("output_tokens", 0)}
                    elif inner.get("type") == "message_stop" and calls:
                        break  # a mensagem com as chamadas terminou: a hatcli assume daqui
                elif kind == "assistant":
                    for block in (event.get("message") or {}).get("content") or []:
                        if block.get("type") == "tool_use":
                            name = block.get("name", "")
                            calls.append({"id": block.get("id") or f"call_{len(calls)}",
                                          "name": name[len(MCP_PREFIX):] if name.startswith(MCP_PREFIX) else name,
                                          "arguments": block.get("input") or {}})
                        elif block.get("type") == "text" and not streamed and block.get("text"):
                            text.append(block["text"])
                            if on_text:
                                on_text(block["text"])
                elif kind == "result":
                    final = event
                    break
        finally:
            done.set()
            _kill(proc)
            err.seek(0)
            stderr = err.read()
        if calls:
            return LLMResponse("".join(text), tool_calls=calls, usage=usage)
        if timed_out.is_set():
            raise ProviderError(f"'{self.binary}' não respondeu a tempo.")
        if stalled.is_set():
            raise _Stalled(f"'{self.binary}' ficou sem responder (travou).")
        if final is None:
            detail = stderr.strip()[-300:]
            raise ProviderError(f"'{self.binary}' terminou sem resposta. {self.login_hint} {detail}".strip())
        if final.get("is_error"):
            detail = str(final.get("result") or final.get("subtype") or stderr.strip())[-300:]
            raise ProviderError(f"'{self.binary}' falhou. {self.login_hint} {detail}".strip())
        if final_usage := final.get("usage"):
            usage = {"input": final_usage.get("input_tokens", 0), "output": final_usage.get("output_tokens", 0)}
        content = "".join(text) or str(final.get("result") or "")
        return LLMResponse(content, usage=usage)


class CodexCliProvider(CliProvider):
    binary = "codex"
    login_hint = "Instale o Codex CLI e rode 'codex login' (entrar com o ChatGPT)."
    models = ("gpt-5-codex", "gpt-5")

    def _command(self, system: str):
        cmd = ["codex", "exec", "--sandbox", "read-only", "--skip-git-repo-check", "--model", self.model, "-"]
        return cmd, ""

    def chat(self, messages, tools=None, on_text=None, on_thinking=None) -> LLMResponse:
        # o codex não tem flag de system prompt: vai junto do texto
        system, prompt = _transcript(messages)
        from .provider import LLMMessage

        merged = [LLMMessage("user", f"{system}{NO_TOOLS}\n\n{prompt}".strip())]
        return super().chat(merged, tools, on_text, on_thinking)

    def _env(self) -> dict:
        env = super()._env()
        env.pop("OPENAI_API_KEY", None)
        return env
