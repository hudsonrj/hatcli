"""Chat interativo no terminal (hatcli chat)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.markdown import Markdown
from rich.markup import escape
from rich.padding import Padding
from rich.panel import Panel
from rich.text import Text

from . import __version__, commands, ui
from .config import PROVIDERS
from .engine import Engine, Events
from .models.registry import model_registry
from .provider import ProviderError
from .security import Permissions
from .session import list_sessions, session_title

console = Console()


def ask_permission(name: str, summary: str) -> str:
    console.print(
        Panel(Text(summary), title=f"[bold]{ui.tool_label(name)}[/bold] quer executar",
              title_align="left", border_style=ui.WARN)
    )
    try:
        answer = console.input("  [bold]s[/bold]im · [bold]n[/bold]ão · [bold]a[/bold] sempre nesta sessão › ")
    except (EOFError, KeyboardInterrupt):
        return "no"
    return {"s": "yes", "sim": "yes", "y": "yes", "a": "always"}.get(answer.strip().lower(), "no")


class ConsoleEvents(Events):
    """Imprime a resposta bloco a bloco, já formatada em Markdown."""

    def __init__(self) -> None:
        self.buffer = ""
        self.status = None

    def start(self) -> None:
        self.status = console.status(f"[{ui.MUTED}]pensando… (ctrl+c interrompe)[/]", spinner="dots")
        self.status.start()

    def stop(self) -> None:
        if self.status:
            self.status.stop()
            self.status = None

    def _print(self, markdown: str) -> None:
        if markdown.strip():
            console.print(Padding(Markdown(markdown.strip("\n")), (0, 2, 1, 2)))

    def text(self, chunk: str) -> None:
        self.buffer += chunk
        cut = self.buffer.rfind("\n\n")
        # só corta fora de blocos de código
        if cut > 0 and self.buffer[:cut].count("```") % 2 == 0:
            self.stop()
            self._print(self.buffer[:cut])
            self.buffer = self.buffer[cut + 2 :]

    def step_end(self, text: str) -> None:
        self.stop()
        self._print(self.buffer)
        self.buffer = ""

    def tool_start(self, call_id: str, name: str, summary: str) -> None:
        self.stop()
        console.print(f"  [{ui.ACCENT}]●[/] [bold]{ui.tool_label(name)}[/] [{ui.MUTED}]{escape(summary[:100])}[/]")

    def tool_end(self, call_id: str, ok: bool, output: str) -> None:
        lines = output.strip().splitlines() or ["(sem saída)"]
        more = f"  (+{len(lines) - 1} linhas)" if len(lines) > 1 else ""
        color = ui.MUTED if ok else ui.ERR
        console.print(f"    [{color}]└ {escape(lines[0][:100])}{more}[/]")
        self.start()

    def notice(self, message: str) -> None:
        console.print(f"  [{ui.MUTED}]· {escape(message)}[/]")

    def plan(self, items: list) -> None:
        self.stop()
        icon = {"feito": "☑", "fazendo": "◐", "a fazer": "☐"}
        for item in items:
            console.print(f"  [{ui.MUTED}]{icon.get(item['status'], '☐')} {escape(item['text'])}[/]")
        self.start()


def run_turn(engine: Engine, text: str, agent: str = "", instructions: str = "", work=None) -> bool:
    events = ConsoleEvents()
    events.start()
    try:
        if work:
            result = work(events)
            events.text(result)
            events.step_end(result)
        elif agent:
            result = engine.run_agent(agent, text, events)
            if engine.messages[-1].content != result:  # agente de plugin, sem LLM
                events.text(result)
                events.step_end(result)
        else:
            engine.ask(text, events, instructions)
        return True
    except (ProviderError, ValueError) as exc:
        console.print(f"[{ui.ERR}]✗ {escape(str(exc))}[/]")
        return False
    finally:
        events.stop()


class HatChat:
    def __init__(self, provider=None, session_name: Optional[str] = None,
                 custom_model_name: Optional[str] = None, permissions: Optional[Permissions] = None,
                 mode: str = "") -> None:
        self.engine = Engine(
            provider=provider,
            session_name=session_name,
            custom_model=custom_model_name,
            permissions=permissions or Permissions("ask", ask_permission),
        )
        if mode:
            self.engine.permissions.mode = mode

    def _banner(self) -> None:
        engine = self.engine
        console.print()
        console.print(Text(ui.LOGO, style=f"bold {ui.ACCENT}"))
        console.print(f"[{ui.MUTED}]v{__version__} · {engine.provider.config.provider}/{engine.model} · "
                      f"{ui.short_path(os.getcwd(), str(Path.home()))}[/]")
        console.print(f"[{ui.MUTED}]modo {engine.permissions.mode} · /help comandos · /mode muda a execução · @arquivo anexa[/]\n")

    def _pick(self, kind: str) -> None:
        engine = self.engine
        if kind == "session":
            items = [(n, session_title(n)) for n in list_sessions()[:20]]
        elif kind == "expert":
            items = [(m.name, m.description) for m in model_registry.list()] + [("off", "desativar")]
        elif kind == "mode":
            items = list(commands.MODE_INFO.items())
        elif kind == "provider":
            items = [(p, "") for p in PROVIDERS]
        else:
            try:
                items = [(n, "") for n in engine.provider.list_models()]
            except ProviderError as exc:
                console.print(f"[{ui.ERR}]{escape(str(exc))}[/]")
                return
        if not items:
            console.print(f"[{ui.MUTED}]Nada para listar.[/]")
            return
        for i, (name, detail) in enumerate(items, 1):
            console.print(f"  [{ui.ACCENT}]{i:>2}[/] {escape(name)} [{ui.MUTED}]{escape(detail[:70])}[/]")
        choice = console.input("número (enter cancela) › ").strip()
        if not choice.isdigit() or not 1 <= int(choice) <= len(items):
            return
        command = {"session": "/session usar", "expert": "/expert", "model": "/model",
                   "mode": "/mode", "provider": "/provider"}[kind]
        self._dispatch(f"{command} {items[int(choice) - 1][0]}")

    def _dispatch(self, line: str) -> bool:
        """Executa um comando "/"; devolve False para sair."""
        out = commands.handle(self.engine, line)
        if out.kind == "quit":
            return False
        if out.kind in ("text", "reset"):
            console.print(Padding(Markdown(out.text), (0, 2)))
        elif out.kind == "error":
            console.print(Padding(Markdown(out.text), (0, 2), style=ui.ERR))
        elif out.kind == "pick":
            self._pick(out.arg)
        elif out.kind == "work":
            run_turn(self.engine, "", work=out.work)
        elif out.kind == "agent":
            run_turn(self.engine, out.text, agent=out.arg)
        elif out.kind == "ask":
            run_turn(self.engine, out.text, instructions=out.instructions)
        return True

    def interactive(self) -> None:
        try:
            import readline  # noqa: F401  edição de linha e histórico
        except ImportError:
            pass
        self._banner()
        while True:
            try:
                line = console.input(f"[bold {ui.ACCENT}]›[/] ").strip()
                if not line:
                    continue
                if line.startswith("/"):
                    if not self._dispatch(line):
                        break
                else:
                    run_turn(self.engine, line)
            except (EOFError, KeyboardInterrupt):
                console.print()
                break
        if len(self.engine.messages) > 1:
            console.print(f"[{ui.MUTED}]Para retomar: hatcli chat --sessao {self.engine.session_name}[/]")
