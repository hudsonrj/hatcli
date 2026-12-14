"""Assinaturas (Claude, ChatGPT) usando o CLI oficial que o usuário já instalou e logou.

A hatcli não lê nem copia o login: ela só executa `claude -p` / `codex exec` como
processo filho, em modo conversa (sem as ferramentas da hatcli).
"""

from __future__ import annotations

import os
import shutil
import subprocess

from .provider import BaseProvider, LLMResponse, ProviderError

SYSTEM_LIMIT = 100_000


def _transcript(messages) -> tuple[str, str]:
    system = "\n\n".join(m.content for m in messages if m.role == "system")
    lines = []
    for m in messages:
        if m.role == "user":
            lines.append(f"Usuário: {m.content}")
        elif m.role == "assistant" and m.content:
            lines.append(f"Assistente: {m.content}")
        elif m.role == "tool":
            lines.append(f"Resultado de {m.name or 'ferramenta'}: {m.content[:2000]}")
    return system[:SYSTEM_LIMIT], "\n\n".join(lines)[-SYSTEM_LIMIT:]


NO_TOOLS = ("\n\nIMPORTANTE: neste provedor você NÃO tem ferramentas (não lê arquivos nem roda comandos). "
            "Nunca escreva chamadas de ferramenta. Responda só com texto; se precisar de um arquivo, "
            "peça ao usuário para colar o conteúdo.")


class CliProvider(BaseProvider):
    binary = ""
    login_hint = ""
    models: tuple[str, ...] = ()

    def _command(self, system: str) -> tuple[list[str], str]:
        raise NotImplementedError

    def _env(self) -> dict:
        return dict(os.environ)

    def chat(self, messages, tools=None, on_text=None, on_thinking=None) -> LLMResponse:
        exe = shutil.which(self.binary)
        if not exe:
            raise ProviderError(f"O CLI '{self.binary}' não está instalado. {self.login_hint}")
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

    def _command(self, system: str):
        cmd = ["claude", "-p", "--output-format", "text", "--tools", "", "--model", self.model]
        cmd += ["--system-prompt", (system or "Você é um assistente de programação.") + NO_TOOLS]
        return cmd, ""

    def _env(self) -> dict:
        env = super()._env()
        env.pop("ANTHROPIC_API_KEY", None)  # senão o CLI cobraria da API em vez da assinatura
        return env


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
