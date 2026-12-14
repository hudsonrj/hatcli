"""Widgets da TUI."""

from __future__ import annotations

from pathlib import Path

from rich.text import Text
from textual import events
from textual.message import Message
from textual.widgets import Markdown, Static, TextArea

from .. import clipboard

from .. import ui

HIDDEN = {".git", ".venv", "venv", "node_modules", "__pycache__", ".hatcli"}


class UserMessage(Static):
    def __init__(self, content: str) -> None:
        super().__init__(content, markup=False, classes="user")


class AssistantMessage(Markdown):
    def __init__(self, content: str = "") -> None:
        super().__init__(content, classes="assistant")


class Notice(Static):
    def __init__(self, content: str, error: bool = False) -> None:
        super().__init__(content, markup=False, classes="notice -error" if error else "notice")


class ToolCard(Static):
    """Uma chamada de ferramenta; clique para ver a saída inteira."""

    PREVIEW = 4

    def __init__(self, name: str, summary: str) -> None:
        super().__init__(classes="tool")
        self.tool = name
        self.summary = " ".join(summary.split())
        self.state = "run"
        self.output = ""
        self.expanded = False

    def on_mount(self) -> None:
        self._draw()

    def finish(self, ok: bool, output: str) -> None:
        self.state = "ok" if ok else "fail"
        self.output = output.strip()
        self._draw()

    def on_click(self) -> None:
        self.expanded = not self.expanded
        self._draw()

    def _draw(self) -> None:
        icon, color = {"run": ("◌", ui.WARN), "ok": ("●", ui.OK), "fail": ("●", ui.ERR)}[self.state]
        text = Text()
        text.append(f"{icon} ", style=color)
        text.append(ui.tool_label(self.tool), style="bold")
        text.append(f"  {self.summary[:120]}", style=ui.MUTED)
        lines = self.output.splitlines()
        shown = lines if self.expanded else lines[: self.PREVIEW]
        for line in shown[:400]:
            text.append(f"\n  │ {line if self.expanded else line[:140]}", style=ui.MUTED)
        if len(lines) > len(shown):
            text.append(f"\n  └ +{len(lines) - len(shown)} linhas (clique para expandir)", style=ui.MUTED)
        self.update(text)


class PlanCard(Static):
    """Lista de tarefas do plano, atualizada no lugar."""

    def __init__(self) -> None:
        super().__init__(classes="tool")

    def show(self, items: list) -> None:
        icon = {"feito": ("☑", ui.OK), "fazendo": ("◐", ui.WARN), "a fazer": ("☐", ui.MUTED)}
        text = Text("Plano", style="bold")
        for item in items:
            mark, color = icon.get(item["status"], ("☐", ui.MUTED))
            text.append(f"\n  {mark} ", style=color)
            text.append(item["text"], style=ui.MUTED if item["status"] == "feito" else "")
        self.update(text)


def file_matches(prefix: str, limit: int = 30) -> list[str]:
    """Caminhos que completam `prefix` (para @arquivo)."""
    head, _, tail = prefix.rpartition("/")
    base = Path(head or ("/" if prefix.startswith("/") else ".")).expanduser()
    try:
        entries = sorted(base.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except OSError:
        return []
    found = []
    for p in entries:
        if p.name in HIDDEN or (p.name.startswith(".") and not tail.startswith(".")):
            continue
        if tail.lower() in p.name.lower():
            path = f"{head}/{p.name}" if head or prefix.startswith("/") else p.name
            found.append(path + ("/" if p.is_dir() else ""))
    return found[:limit]


class Prompt(TextArea):
    """Caixa de entrada: enter envia, ctrl+j quebra linha, ↑/↓ histórico."""

    class Submitted(Message):
        def __init__(self, text: str) -> None:
            super().__init__()
            self.text = text

    class Menu(Message):
        """Tecla destinada ao menu de sugestões."""

        def __init__(self, key: str) -> None:
            super().__init__()
            self.key = key

    def __init__(self, **kwargs) -> None:
        super().__init__(show_line_numbers=False, soft_wrap=True, compact=True, **kwargs)
        self.past: list[str] = []
        self.position = 0
        self.menu_open = False

    async def _on_key(self, event: events.Key) -> None:
        key = event.key
        if self.menu_open and key in ("up", "down", "tab", "enter", "escape"):
            event.stop()
            event.prevent_default()
            self.post_message(self.Menu(key))
        elif key == "enter":
            event.stop()
            event.prevent_default()
            if self.text.strip():
                self.post_message(self.Submitted(self.text.strip()))
        elif key in ("ctrl+v", "shift+insert", "ctrl+shift+v"):
            event.stop()
            event.prevent_default()
            text = clipboard.paste() or self.app.clipboard
            if text:
                self.insert(text)
        elif key in ("ctrl+j", "shift+enter", "alt+enter"):
            event.stop()
            event.prevent_default()
            self.insert("\n")
        elif key == "up" and self.cursor_location[0] == 0 and self.position > 0:
            event.stop()
            event.prevent_default()
            self.position -= 1
            self.set_text(self.past[self.position])
        elif key == "down" and self.position < len(self.past) and \
                self.cursor_location[0] == self.document.line_count - 1:
            event.stop()
            event.prevent_default()
            self.position += 1
            self.set_text(self.past[self.position] if self.position < len(self.past) else "")
        else:
            await super()._on_key(event)

    def set_text(self, text: str) -> None:
        self.text = text
        self.move_cursor(self.document.end)

    def remember(self, text: str) -> None:
        if not self.past or self.past[-1] != text:
            self.past.append(text)
        self.position = len(self.past)
