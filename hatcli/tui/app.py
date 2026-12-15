"""TUI da hatcli (Textual)."""

from __future__ import annotations

import os
import re
import subprocess
import threading
import time
from concurrent.futures import Future
from pathlib import Path
from typing import Optional

from rich.text import Text
from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.theme import Theme
from textual.widgets import OptionList, Static, TextArea
from textual.widgets.option_list import Option

from .. import __version__, clipboard, commands, plugins, ui
from ..config import CONFIG, PROVIDERS
from ..engine import Engine, Events
from ..models.registry import model_registry
from ..provider import ProviderError
from ..security import Permissions
from ..session import list_infos, list_sessions, session_title
from ..skills import skill_registry
from .screens import Permission, Picker, SessionPicker
from .widgets import AssistantMessage, Notice, PlanCard, Prompt, ToolCard, UserMessage, file_matches

DARK = Theme(
    name="hatcli", dark=True, primary=ui.ACCENT, secondary="#bb9af7", accent=ui.ACCENT,
    background="#0f1117", surface="#171a23", panel="#2a2f42", foreground="#c8d0ea",
    success=ui.OK, warning=ui.WARN, error=ui.ERR,
)
LIGHT = Theme(
    name="hatcli-light", dark=False, primary="#2e5cc5", secondary="#7847bd", accent="#2e5cc5",
    background="#fbfbfd", surface="#eef0f6", panel="#c9cfdf", foreground="#232738",
    success="#33761c", warning="#8c5a00", error="#b3261e",
)
SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"


class UIEvents(Events):
    """Leva os eventos da thread do motor para a interface."""

    def __init__(self, app: "HatTUIApp") -> None:
        self.app = app

    def _call(self, fn, *args) -> None:
        if not self.app.is_running:
            return
        try:
            self.app.call_from_thread(fn, *args)
        except RuntimeError:  # o app está fechando
            pass

    def text(self, chunk: str) -> None:
        self.app.pending.append(chunk)

    def thinking(self, chunk: str) -> None:
        self.app.activity = "raciocinando"

    def step_end(self, text: str) -> None:
        self._call(self.app.finish_step, text)

    def tool_start(self, call_id: str, name: str, summary: str) -> None:
        self._call(self.app.add_tool, call_id, name, summary)

    def tool_end(self, call_id: str, ok: bool, output: str) -> None:
        self._call(self.app.end_tool, call_id, ok, output)

    def notice(self, message: str) -> None:
        self._call(self.app.notice, message)

    def plan(self, items: list) -> None:
        self._call(self.app.show_plan, items)


class HatTUIApp(App):
    TITLE = "hatcli"
    CSS_PATH = "app.tcss"
    ENABLE_COMMAND_PALETTE = False

    BINDINGS = [
        Binding("escape", "interrupt", "Interromper", show=False),
        Binding("ctrl+c", "ctrl_c", "Sair", show=False, priority=True),
        Binding("ctrl+q", "quit", "Sair", show=False),
        Binding("ctrl+p", "palette", "Comandos", show=False, priority=True),
        Binding("ctrl+o", "sessions", "Sessões", show=False, priority=True),
        Binding("ctrl+n", "command('/new')", "Nova conversa", show=False, priority=True),
        Binding("ctrl+t", "toggle_theme", "Tema", show=False, priority=True),
        Binding("shift+tab", "cycle_mode", "Modo", show=False, priority=True),
        Binding("ctrl+y", "copy_last", "Copiar resposta", show=False, priority=True),
        Binding("f1", "command('/help')", "Ajuda", show=False),
    ]

    def __init__(self, provider=None, session_name: Optional[str] = None,
                 custom_model: Optional[str] = None, mode: str = "") -> None:
        super().__init__()
        self.engine = Engine(
            provider=provider, session_name=session_name, custom_model=custom_model,
            permissions=Permissions(mode or "ask", self._confirm),
        )
        self.plan_card: Optional[PlanCard] = None
        self.pending: list[str] = []
        self.live: Optional[AssistantMessage] = None
        self.live_text = ""
        self.cards: dict[str, ToolCard] = {}
        self.busy = False
        self.activity = ""
        self.started = 0.0
        self.ticks = 0
        self.turn: Optional[threading.Thread] = None
        self.waiting: Optional[Future] = None
        self.menu_values: list[tuple[str, str]] = []
        self.last_ctrl_c = 0.0
        try:
            self.branch = subprocess.run(
                ["git", "branch", "--show-current"], capture_output=True, text=True, timeout=3
            ).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            self.branch = ""

    # ------------------------------------------------------------ layout
    def compose(self) -> ComposeResult:
        yield Static(id="topbar")
        yield VerticalScroll(id="chat", can_focus=False)
        yield OptionList(id="menu")
        with Horizontal(id="composer"):
            yield Static("›", id="mark")
            yield Prompt(id="prompt", placeholder="Peça algo, use / para comandos ou @ para anexar arquivos")
        yield Static(id="status")
        yield Static("enter envia · shift+tab modo · ctrl+j nova linha · ctrl+p comandos · ctrl+o sessões · esc interrompe",
                     id="hints")

    def on_mount(self) -> None:
        self.register_theme(DARK)
        self.register_theme(LIGHT)
        self.theme = "hatcli-light" if CONFIG.theme.endswith("light") else "hatcli"
        self.query_one("#menu", OptionList).can_focus = False
        self.set_interval(0.1, self._tick)
        self.render_history()
        self._update_bars()
        for problem in CONFIG.validate():
            self.notice(f"{problem}. Saia e rode: hatcli setup", error=True)
        if plugins.untrusted_plugins():
            self.notice("Este projeto tem plugins que não foram carregados. Se confia nele, rode: hatcli trust")
        self.query_one(Prompt).focus()

    def _welcome(self) -> Static:
        text = Text(justify="center")
        text.append(ui.LOGO + "\n\n", style=f"bold {ui.ACCENT}")
        text.append("Seu assistente de programação no terminal\n\n", style="bold")
        for key, what in (("/help", "ver os comandos"), ("@arquivo", "anexar um arquivo"),
                          ("/expert", "ativar um especialista"), ("/model", "trocar de modelo")):
            text.append(f"{key:>9}", style=ui.ACCENT)
            text.append(f"  {what:<24}\n", style=ui.MUTED)
        return Static(text, id="welcome")

    def _update_bars(self) -> None:
        home = str(Path.home())
        top = Text()
        top.append("◆ hatcli", style=f"bold {ui.ACCENT}")
        top.append(f" {__version__}   {ui.short_path(os.getcwd(), home)}")
        if self.branch:
            top.append(f"  ⎇ {self.branch}")
        self.query_one("#topbar", Static).update(top)

        engine = self.engine
        status = Text()
        if self.busy:
            frame = SPINNER[self.ticks % len(SPINNER)]
            status.append(f"{frame} {self.activity} {time.monotonic() - self.started:.0f}s · esc interrompe  ",
                          style=ui.WARN)
        status.append(f"{engine.provider.config.provider}/{engine.model}")
        if engine.custom_model:
            status.append(f"  ★ {engine.custom_model.name}", style=ui.ACCENT)
        mode = engine.permissions.mode
        label, color = {"plan": ("PLANO", ui.OK), "ask": ("perguntar", ui.MUTED),
                        "edits": ("editar", ui.WARN), "auto": ("⚠ AUTOMÁTICO", ui.ERR)}.get(mode, (mode, ui.MUTED))
        status.append(f"  ⇥ {label}", style=color)
        from .. import policy

        blocked = [c for c in policy.CAPS if policy.state(c) == "off" and c != "skills"]
        if blocked:
            status.append("  ⛔ " + ",".join(blocked), style=ui.WARN)
        if engine.profile != "dev":
            status.append(f"  ☺ {engine.profile}", style=ui.ACCENT)
        if engine.active_specialist:
            status.append(f"  ◆ {engine.active_specialist}", style=ui.ACCENT)
        elif engine.auto_agent:
            status.append("  ◇ auto", style=ui.MUTED)
        if not self.busy and len(engine.messages) > 2:
            used, limit = engine.context_usage()
            status.append(f"  · contexto {min(100, used * 100 // max(limit, 1))}%", style=ui.MUTED)
        total = engine.usage["input"] + engine.usage["output"]
        if total:
            status.append(f"  · {total:,} tokens".replace(",", "."))
        avoided, percent = engine.graph_report()
        if avoided:
            status.append(f"  · graft −{ui.compact_tokens(avoided)} (~{percent}%)", style=ui.OK)
        self.query_one("#status", Static).update(status)

    def _tick(self) -> None:
        self.ticks += 1
        self._flush()
        if self.busy:
            self._update_bars()

    # ------------------------------------------------------------ mensagens
    @property
    def chat(self) -> VerticalScroll:
        return self.query_one("#chat", VerticalScroll)

    def add(self, widget) -> None:
        for welcome in self.query("#welcome"):
            welcome.remove()
        follow = self.chat.scroll_y >= self.chat.max_scroll_y - 2
        self.chat.mount(widget)
        if follow:
            self.chat.anchor()

    def notice(self, message: str, error: bool = False) -> None:
        self.add(Notice(message, error))

    def _flush(self) -> None:
        if not self.pending:
            return
        chunks, self.pending = self.pending, []
        self.live_text += "".join(chunks)
        self.activity = "respondendo"
        if self.live is None:
            self.live = AssistantMessage(self.live_text)
            self.add(self.live)
        else:  # espera a montagem: atualizar antes dela perderia o texto
            self.live.call_after_refresh(self.live.update, self.live_text)

    def finish_step(self, text: str) -> None:
        self._flush()
        self.live, self.live_text = None, ""

    def show_plan(self, items: list) -> None:
        if self.plan_card is None or not self.plan_card.is_attached:
            self.plan_card = PlanCard()
            self.add(self.plan_card)
        self.plan_card.show(items)

    def add_tool(self, call_id: str, name: str, summary: str) -> None:
        card = ToolCard(name, summary)
        self.cards[call_id] = card
        self.activity = f"executando {ui.tool_label(name)}"
        self.add(card)

    def end_tool(self, call_id: str, ok: bool, output: str) -> None:
        if card := self.cards.pop(call_id, None):
            card.finish(ok, output)
        self.activity = "pensando"

    def render_history(self) -> None:
        self.chat.remove_children()
        calls: dict[str, ToolCard] = {}
        widgets = []
        for message in self.engine.messages:
            if message.role == "user":
                widgets.append(UserMessage(message.content.split("\n\n--- Conteúdo de @")[0]))
            elif message.role == "assistant":
                if message.content:
                    widgets.append(AssistantMessage(message.content))
                for call in message.tool_calls:
                    card = ToolCard(call["name"], str(call.get("arguments", "")))
                    calls[call["id"]] = card
                    widgets.append(card)
            elif message.role == "tool" and message.tool_call_id in calls:
                card = calls[message.tool_call_id]
                card.state = "fail" if message.content.startswith("ERRO") else "ok"
                card.output = message.content.strip()
        self.chat.mount_all(widgets or [self._welcome()])
        if widgets:
            self.chat.anchor()

    # ------------------------------------------------------------ envio
    def on_prompt_submitted(self, event: Prompt.Submitted) -> None:
        text = event.text
        prompt = self.query_one(Prompt)
        if self.busy:
            self.notify("Aguarde a resposta ou aperte esc para interromper.", severity="warning")
            return
        prompt.remember(text)
        prompt.text = ""
        self._close_menu()
        # "/caminho/arquivo explique" não é um comando
        if text.startswith("/") and "/" not in text.split()[0][1:]:
            self.run_command(text)
        else:
            self.add(UserMessage(text))
            self.send(text)

    def run_command(self, line: str) -> None:
        if self.busy:
            self.notify("Aguarde a resposta terminar.", severity="warning")
            return
        if line.strip().split()[0] in ("/copy", "/copiar"):
            if "all" in line or "tudo" in line:
                text = "\n\n".join(f"{'Você' if m.role == 'user' else 'hatcli'}: {m.content}"
                                   for m in self.engine.messages if m.role in ("user", "assistant") and m.content.strip())
                self.copy_text(text, "Conversa")
            else:
                self.action_copy_last()
            return
        out = commands.handle(self.engine, line)
        if out.kind == "quit":
            self.exit()
        elif out.kind == "text":
            self.add(AssistantMessage(out.text))
        elif out.kind == "error":
            self.notice(out.text, error=True)
        elif out.kind == "reset":
            self.render_history()
            self.notify(out.text.replace("`", ""))
        elif out.kind == "pick":
            self.open_picker(out.arg)
        elif out.kind == "work":
            self.send("", work=out.work)
        elif out.kind in ("agent", "ask"):
            self.add(UserMessage(line))
            self.send(out.text, agent=out.arg, instructions=out.instructions)
        self._update_bars()

    def send(self, text: str, agent: str = "", instructions: str = "", work=None) -> None:
        self.busy, self.activity, self.started = True, "pensando", time.monotonic()
        self.pending, self.live, self.live_text = [], None, ""
        events = UIEvents(self)

        def turn() -> None:
            error = ""
            try:
                if work:
                    result = work(events)
                    events.text(result)
                    events.step_end(result)
                elif agent:
                    result = self.engine.run_agent(agent, text, events)
                    if self.engine.messages[-1].content != result:  # agente de plugin, sem LLM
                        events.text(result)
                        events.step_end(result)
                else:
                    self.engine.ask(text, events, instructions)
            except (ProviderError, ValueError) as exc:
                error = str(exc)
            except Exception as exc:  # nunca derrubar a interface
                error = f"Erro inesperado: {type(exc).__name__}: {exc}"
            events._call(self._turn_done, error)

        self.turn = threading.Thread(target=turn, daemon=True)
        self.turn.start()
        self._update_bars()

    def _turn_done(self, error: str) -> None:
        self.finish_step("")
        for card in self.cards.values():
            card.finish(False, "interrompido")
        self.cards.clear()
        self.busy = False
        if error:
            self.notice(error, error=True)
        self._update_bars()

    # ------------------------------------------------------------ permissão
    def _confirm(self, name: str, summary: str) -> str:
        """Chamado pela thread do motor: abre o modal e espera a resposta."""
        answer: Future = Future()
        self.waiting = answer

        def show() -> None:
            self.push_screen(Permission(name, summary), lambda r: answer.done() or answer.set_result(r or "no"))

        try:
            self.call_from_thread(show)
        except RuntimeError:
            return "no"
        return answer.result()

    # ------------------------------------------------------------ menu / e @
    def _close_menu(self) -> None:
        self.query_one("#menu", OptionList).remove_class("-open")
        self.query_one(Prompt).menu_open = False
        self.menu_values = []

    def _suggestions(self) -> list[tuple[str, str, str]]:
        """(texto a substituir, novo texto, descrição)"""
        prompt = self.query_one(Prompt)
        row, col = prompt.cursor_location
        before = prompt.document.get_line(row)[:col]
        if row == 0 and re.fullmatch(r"/[\w_]*", before):
            found = [(before, f"{c} ", d) for c, d in commands.COMMANDS.items() if c.startswith(before)]
            if len(before) > 1:
                found += [(before, f"/{s.name} ", s.description)
                          for s in skill_registry.list() if s.name.startswith(before[1:])]
            return [] if len(found) == 1 and found[0][1].strip() == before else found
        if match := re.search(r"(?:^|\s)@([^\s]*)$", before):
            prefix = match.group(1)
            paths = file_matches(prefix)
            return [] if paths == [prefix] else [(f"@{prefix}", f"@{p}", "") for p in paths]
        return []

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        self._refresh_menu()

    def _refresh_menu(self) -> None:
        found = self._suggestions()
        if not found:
            self._close_menu()
            return
        menu = self.query_one("#menu", OptionList)
        menu.clear_options()
        for _, new, detail in found[:40]:
            label = Text(new.strip())
            if detail:
                label.append(f"  {detail[:70]}", style=ui.MUTED)
            menu.add_option(Option(label))
        menu.highlighted = 0
        menu.add_class("-open")
        self.query_one(Prompt).menu_open = True
        self.menu_values = [(old, new) for old, new, _ in found[:40]]

    def _accept(self, index: int, submit: bool = False) -> None:
        old, new = self.menu_values[index]
        prompt = self.query_one(Prompt)
        row, col = prompt.cursor_location
        self._close_menu()
        prompt.replace(new, (row, col - len(old)), (row, col))
        # comandos sem argumento executam direto no enter
        if submit and new.strip() in ("/help", "/new", "/resume", "/sessions", "/model", "/expert", "/mode", "/plan",
                                      "/auto", "/provider", "/compact", "/context", "/undo", "/todo", "/quit", "/copy", "/especialista", "/receitas", "/permissoes", "/web"):
            self.post_message(Prompt.Submitted(new.strip()))

    def on_prompt_menu(self, event: Prompt.Menu) -> None:
        menu = self.query_one("#menu", OptionList)
        if event.key == "up":
            menu.action_cursor_up()
        elif event.key == "down":
            menu.action_cursor_down()
        elif event.key == "escape":
            self._close_menu()
        elif menu.highlighted is not None and self.menu_values:
            old, new = self.menu_values[menu.highlighted]
            if event.key == "enter" and old == new.strip():
                self._close_menu()
                self.post_message(Prompt.Submitted(self.query_one(Prompt).text.strip()))
            else:
                self._accept(menu.highlighted, submit=event.key == "enter")

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if event.option_list.id == "menu":
            self._accept(event.option_index, submit=True)
            self.query_one(Prompt).focus()

    # ------------------------------------------------------------ seletores
    def open_picker(self, kind: str) -> None:
        if kind == "session":
            infos = list_infos()[:200]
            if not infos:
                self.notify("Nenhuma conversa salva ainda.")
                return
            self.push_screen(SessionPicker(infos, os.getcwd()),
                             lambda value: value and self.run_command("/resume " + value))
        elif kind == "expert":
            items = [(m.name, m.description) for m in model_registry.list()] + [("off", "sem especialista")]
            self._pick("Especialistas", items, "/expert ")
        elif kind == "mode":
            self._pick("Modo de execução", list(commands.MODE_INFO.items()), "/mode ")
        elif kind == "provider":
            self._pick("Provedor de IA", [(p, "") for p in PROVIDERS], "/provider ")
        else:
            self.notify("Buscando modelos…", timeout=2)
            self._load_models()

    @work(thread=True)
    def _load_models(self) -> None:
        try:
            items = [(n, "atual" if n == self.engine.model else "") for n in self.engine.provider.list_models()]
        except ProviderError as exc:
            self.call_from_thread(self.notice, str(exc), True)
            return
        self.call_from_thread(self._pick, "Modelos disponíveis", items, "/model ")

    def _pick(self, title: str, items: list[tuple[str, str]], command: str) -> None:
        if not items:
            self.notify("Nada para listar ainda.")
            return
        self.push_screen(Picker(title, items), lambda value: value and self.run_command(command + value))

    # ------------------------------------------------------------ ações
    def action_command(self, line: str) -> None:
        self.run_command(line)

    def action_sessions(self) -> None:
        self.open_picker("session")

    def action_palette(self) -> None:
        def chosen(value: Optional[str]) -> None:
            if not value:
                return
            if value in ("/agent", "/skill", "/session", "/list", "/import", "/routine", "/parallel", "/graph", "/memory"):
                self.query_one(Prompt).set_text(value + " ")
            else:
                self.run_command(value)

        self.push_screen(Picker("Comandos", list(commands.COMMANDS.items())), chosen)

    def action_interrupt(self) -> None:
        if self.busy:
            self.engine.cancel.set()
            self.activity = "interrompendo"

    def copy_text(self, text: str, what: str = "Seleção") -> None:
        if not text:
            self.notify("Nada para copiar.", severity="warning")
            return
        self.copy_to_clipboard(text)  # OSC 52 (terminais que suportam)
        ok = clipboard.copy(text)
        self.notify(f"{what} copiada." if ok else f"{what} copiada (se o terminal permitir). {clipboard.hint()}".strip())

    def action_copy_last(self) -> None:
        last = next((m.content for m in reversed(self.engine.messages)
                     if m.role == "assistant" and m.content.strip()), "")
        self.copy_text(last, "Última resposta")

    def action_ctrl_c(self) -> None:
        prompt = self.query_one(Prompt)
        if self.busy:
            self.action_interrupt()
        elif prompt.selected_text or self.screen.get_selected_text():
            self.copy_text(prompt.selected_text or self.screen.get_selected_text() or "")
        elif prompt.text:
            prompt.text = ""
        elif time.monotonic() - self.last_ctrl_c < 2:
            self.exit()
        else:
            self.last_ctrl_c = time.monotonic()
            self.notify("Aperte ctrl+c de novo para sair.")

    def action_cycle_mode(self) -> None:
        order = ["plan", "ask", "edits", "auto"]
        mode = self.engine.permissions.mode
        nxt = order[(order.index(mode) + 1) % 4] if mode in order else "ask"
        self.run_command(f"/mode {nxt}")

    def action_toggle_theme(self) -> None:
        self.theme = "hatcli-light" if self.theme == "hatcli" else "hatcli"

    async def action_quit(self) -> None:
        self.exit()

    def exit(self, *args, **kwargs) -> None:
        self.engine.cancel.set()
        if self.waiting and not self.waiting.done():
            self.waiting.set_result("no")
        super().exit(*args, **kwargs)
