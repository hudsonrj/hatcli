"""Janelas modais: seletor com filtro e pedido de autorização."""

from __future__ import annotations

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, OptionList, Static
from textual.widgets.option_list import Option

from .. import ui


class Picker(ModalScreen):
    """Lista filtrável; devolve o valor escolhido ou None."""

    BINDINGS = [
        Binding("escape", "dismiss(None)", "Fechar"),
        Binding("down", "move(1)", show=False),
        Binding("up", "move(-1)", show=False),
    ]

    def __init__(self, title: str, items: list[tuple[str, str]]) -> None:
        super().__init__()
        self.heading = title
        self.items = items
        self.visible_items: list[tuple[str, str]] = []

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Static(self.heading, classes="dialog-title")
            yield Input(placeholder="digite para filtrar…")
            yield OptionList()
            yield Static("↑↓ escolher · enter confirmar · esc fechar", classes="dialog-help")

    def on_mount(self) -> None:
        self._fill("")

    def _fill(self, query: str) -> None:
        options = self.query_one(OptionList)
        options.clear_options()
        q = query.lower()
        self.visible_items = [i for i in self.items if q in f"{i[0]} {i[1]}".lower()]
        for name, detail in self.visible_items:
            label = Text(name)
            if detail:
                label.append(f"  {detail[:60]}", style=ui.MUTED)
            options.add_option(Option(label))
        if self.visible_items:
            options.highlighted = 0

    def action_move(self, step: int) -> None:
        options = self.query_one(OptionList)
        options.action_cursor_down() if step > 0 else options.action_cursor_up()

    def on_input_changed(self, event: Input.Changed) -> None:
        self._fill(event.value)

    def on_input_submitted(self) -> None:
        index = self.query_one(OptionList).highlighted
        if index is not None and self.visible_items:
            self.dismiss(self.visible_items[index][0])

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(self.visible_items[event.option_index][0])


class SessionPicker(Picker):
    """Como no Claude Code/Codex: título, quando, nº de pedidos e pasta; filtra por texto."""

    BINDINGS = Picker.BINDINGS + [Binding("ctrl+g", "toggle_all", "Todas as pastas", show=False, priority=True)]

    def __init__(self, infos: list[dict], here: str) -> None:
        super().__init__("Retomar conversa", [])
        self.infos = infos
        self.here = here
        self.show_all = not any(i["cwd"] == here for i in infos)

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Static(self.heading, classes="dialog-title")
            yield Input(placeholder="digite para buscar…")
            yield OptionList()
            yield Static("", classes="dialog-help", id="session-help")

    def on_mount(self) -> None:
        self._fill("")

    def action_toggle_all(self) -> None:
        self.show_all = not self.show_all
        self._fill(self.query_one(Input).value)

    def _fill(self, query: str) -> None:
        options = self.query_one(OptionList)
        options.clear_options()
        q = query.lower()
        rows = [i for i in self.infos if (self.show_all or i["cwd"] == self.here)
                and q in f"{i['title']} {i['cwd']}".lower()]
        self.visible_items = [(i["name"], i["title"]) for i in rows]
        for i in rows:
            label = Text(i["title"][:70])
            label.append(f"\n   {i['ago']} · {i['turns']} pedido(s)", style=ui.MUTED)
            if self.show_all:
                label.append(f" · {i['cwd']}", style=ui.MUTED)
            options.add_option(Option(label))
        if rows:
            options.highlighted = 0
        scope = "todas as pastas" if self.show_all else "esta pasta"
        self.query_one("#session-help", Static).update(
            f"{len(rows)} em {scope} · enter retoma · ctrl+g pastas · esc")


class Permission(ModalScreen):
    """Devolve 'yes', 'always' ou 'no'."""

    BINDINGS = [
        Binding("s", "dismiss('yes')", "Sim"),
        Binding("y", "dismiss('yes')", "Sim", show=False),
        Binding("a", "dismiss('always')", "Sempre"),
        Binding("n", "dismiss('no')", "Não"),
        Binding("escape", "dismiss('no')", "Não", show=False),
        Binding("left", "app.focus_previous", show=False),
        Binding("right", "app.focus_next", show=False),
    ]

    def __init__(self, name: str, summary: str) -> None:
        super().__init__()
        self.tool = name
        self.summary = summary

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog -permission"):
            yield Static(f"Permitir {ui.tool_label(self.tool)}?", classes="dialog-title")
            with VerticalScroll(classes="command"):
                yield Static(self.summary, markup=False)
            with Horizontal(classes="buttons"):
                yield Button("Sim (s)", id="yes", variant="success")
                yield Button("Sempre (a)", id="always", variant="warning")
                yield Button("Não (n)", id="no", variant="error")

    def on_mount(self) -> None:
        # o foco começa em "Não": um enter distraído não autoriza nada
        self.query_one("#no", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id)
