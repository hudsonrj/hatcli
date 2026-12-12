"""Aplicação TUI principal da hatcli usando Textual.

Interface profissional no estilo OpenCode com:
- Sidebar de navegação (sessões, skills, agentes)
- Área principal de chat com histórico e streaming
- Barra de entrada na parte inferior
- Barra de status com provedor, modelo, sessão
- Painel de ferramentas executando
- Temas claro/escuro
- Atalhos de teclado
"""

from __future__ import annotations

import asyncio
from typing import Optional

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
from textual.widgets import (
    Header,
    Footer,
    Input,
    Static,
    Button,
    ListView,
    ListItem,
    Label,
    Select,
    TabbedContent,
    TabPane,
    Markdown,
    Switch,
)
from textual.reactive import reactive
from textual.binding import Binding
from textual.message import Message
from rich.markdown import Markdown as RichMarkdown
from rich.syntax import Syntax
from rich.panel import Panel
from rich.console import Group

from ..config import CONFIG
from ..provider import get_provider, LLMMessage, LLMTool
from ..tools import TOOL_DEFS, execute_tool, NATIVE_TOOLS
from ..security import security_policy
from ..context import inject_context
from ..skills.registry import skill_registry
from ..agents.registry import agent_registry
from ..session import list_sessions, save_session, load_session, delete_session, SESSIONS_DIR
from ..plugins import load_skills_from_folder, load_agents_from_folder

# Carrega plugins customizados na inicialização
load_skills_from_folder("skills_custom")
load_agents_from_folder("agents_custom")


class ToolCallWidget(Static):
    """Widget que exibe uma chamada de ferramenta em execução."""

    def __init__(self, tool_name: str, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.tool_name = tool_name
        self.status = "executando"
        self.result: Optional[str] = None

    def update_status(self, status: str, result: Optional[str] = None) -> None:
        self.status = status
        self.result = result
        if status == "executando":
            self.update(f"[dim yellow]⟳[/dim yellow] {self.tool_name}...")
        elif status == "ok":
            self.update(f"[green]✓[/green] {self.tool_name}")
        else:
            self.update(f"[red]✗[/red] {self.tool_name}")


class ChatMessage(Static):
    """Uma mensagem de chat no histórico."""

    def __init__(self, role: str, content: str, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.role = role
        self.content = content
        self._render()

    def _render(self) -> None:
        if self.role == "user":
            self.update(f"[bold green]Você:[/bold green]\n{self.content}")
            self.styles.margin = (1, 0, 1, 2)
        elif self.role == "assistant":
            self.update(f"[bold cyan]hatcli:[/bold cyan]\n{self.content}")
            self.styles.margin = (1, 0, 1, 2)
        elif self.role == "tool":
            self.update(f"[bold yellow]🔧 Ferramenta:[/bold yellow]\n{self.content}")
            self.styles.margin = (1, 0, 1, 2)
        elif self.role == "system":
            self.update(f"[dim]System: {self.content}[/dim]")
            self.styles.margin = (0, 0, 0, 2)
            self.styles.display = "none"


class HatTUIApp(App):
    """Aplicação TUI da hatcli."""

    CSS = """
    Screen {
        layout: vertical;
    }

    #header {
        dock: top;
        height: 3;
        background: $surface;
        color: $text;
        padding: 0 1;
    }

    #status-bar {
        dock: bottom;
        height: 1;
        background: $surface;
        color: $text-muted;
        padding: 0 1;
    }

    #main-container {
        layout: horizontal;
        height: 1fr;
    }

    #sidebar {
        width: 30;
        background: $surface-lighten-1;
        padding: 1;
        border-right: vkey $border;
    }

    #sidebar-title {
        text-align: center;
        text-style: bold;
        margin-bottom: 1;
        color: $primary;
    }

    #sidebar-section {
        margin-bottom: 1;
    }

    #sidebar-section-title {
        text-style: bold;
        color: $text-muted;
        margin-bottom: 1;
    }

    #chat-area {
        width: 1fr;
        layout: vertical;
        padding: 1;
    }

    #chat-history {
        width: 1fr;
        height: 1fr;
        overflow-y: auto;
        padding: 1;
        border: none;
    }

    #input-container {
        dock: bottom;
        height: 5;
        layout: horizontal;
        padding: 1;
    }

    #message-input {
        width: 1fr;
        margin-right: 1;
    }

    #send-button {
        width: 12;
    }

    #tools-panel {
        dock: right;
        width: 0;
        height: 1fr;
        background: $surface-lighten-1;
        border-left: vkey $border;
        overflow-y: auto;
    }

    #tools-panel.visible {
        width: 40;
    }

    .skill-item, .agent-item, .session-item {
        padding: 0 1;
        margin: 0 0 1 0;
        background: $surface;
        border: none;
        color: $text;
    }

    .skill-item:hover, .agent-item:hover, .session-item:hover {
        background: $primary-lighten-3;
    }

    .skill-item.selected, .agent-item.selected, .session-item.selected {
        background: $primary;
        color: $text-primary;
    }

    .tool-widget {
        margin: 1 0;
        padding: 1;
        background: $surface;
        border: solid $border;
    }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit", "Sair", show=True),
        Binding("ctrl+l", "clear", "Limpar", show=True),
        Binding("ctrl+s", "save_session", "Salvar sessão", show=True),
        Binding("ctrl+n", "new_session", "Nova sessão", show=True),
        Binding("tab", "focus_next", "Próximo", show=False),
        Binding("f1", "toggle_theme", "Tema", show=True),
        Binding("f2", "toggle_tools", "Ferramentas", show=True),
        Binding("ctrl+enter", "send_message", "Enviar", show=True),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.provider = get_provider(CONFIG)
        self.session_name: Optional[str] = None
        self.messages: list[LLMMessage] = [
            LLMMessage(
                role="system",
                content=CONFIG.system_prompt
                or "Você é a hatcli, uma ferramenta de programação útil, direta e em português.",
            )
        ]
        self.is_streaming = False
        self.current_stream_content = ""
        self.stream_message_widget: Optional[ChatMessage] = None
        self.tool_widgets: dict[str, ToolCallWidget] = {}

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static("hatcli", id="header", classes="header")
        yield Static(id="status-bar")

        with Horizontal(id="main-container"):
            # Sidebar
            with Vertical(id="sidebar"):
                yield Label("hatcli", id="sidebar-title")
                yield Label("Sessões", classes="sidebar-section-title")
                yield ListView(id="session-list", classes="sidebar-section")
                yield Label("Skills", classes="sidebar-section-title")
                yield ListView(id="skill-list", classes="sidebar-section")
                yield Label("Agentes", classes="sidebar-section-title")
                yield ListView(id="agent-list", classes="sidebar-section")

            # Área principal de chat
            with Vertical(id="chat-area"):
                yield ScrollableContainer(id="chat-history")
                with Horizontal(id="input-container"):
                    yield Input(placeholder="Digite sua mensagem... (Ctrl+Enter para enviar)", id="message-input")
                    yield Button("Enviar", id="send-button", variant="primary")

            # Painel de ferramentas (inicialmente oculto)
            with Vertical(id="tools-panel"):
                yield Label("Ferramentas", classes="sidebar-section-title")
                yield ScrollableContainer(id="tools-list")

        yield Footer()

    def on_mount(self) -> None:
        """Inicializa a aplicação após o montagem."""
        self._update_status_bar()
        self._load_sessions()
        self._load_skills()
        self._load_agents()
        self._add_system_message("Bem-vindo à hatcli! Digite sua mensagem ou use @arquivo para incluir contexto.")
        self.query_one("#message-input", Input).focus()

    # ------------------------------------------------------------------ #
    # Atualização de status
    # ------------------------------------------------------------------ #
    def _update_status_bar(self) -> None:
        status = f"Provedor: {CONFIG.provider} | Modelo: {CONFIG.model}"
        if self.session_name:
            status += f" | Sessão: {self.session_name}"
        self.query_one("#status-bar", Static).update(status)

    # ------------------------------------------------------------------ #
    # Carregamento de listas
    # ------------------------------------------------------------------ #
    def _load_sessions(self) -> None:
        list_view = self.query_one("#session-list", ListView)
        list_view.clear()
        for nome in list_sessions():
            list_view.append(ListItem(Label(nome, classes="session-item")))

    def _load_skills(self) -> None:
        list_view = self.query_one("#skill-list", ListView)
        list_view.clear()
        for skill in skill_registry.list():
            list_view.append(ListItem(Label(skill.name, classes="skill-item")))

    def _load_agents(self) -> None:
        list_view = self.query_one("#agent-list", ListView)
        list_view.clear()
        for agent in agent_registry.list():
            list_view.append(ListItem(Label(agent.name, classes="agent-item")))

    # ------------------------------------------------------------------ #
    # Mensagens de chat
    # ------------------------------------------------------------------ #
    def _add_system_message(self, content: str) -> None:
        history = self.query_one("#chat-history", ScrollableContainer)
        history.mount(ChatMessage("system", content))
        history.scroll_end()

    def _add_user_message(self, content: str) -> None:
        history = self.query_one("#chat-history", ScrollableContainer)
        history.mount(ChatMessage("user", content))
        history.scroll_end()

    def _add_assistant_message(self, content: str) -> None:
        history = self.query_one("#chat-history", ScrollableContainer)
        history.mount(ChatMessage("assistant", content))
        history.scroll_end()

    def _add_tool_message(self, tool_name: str, content: str) -> None:
        history = self.query_one("#chat-history", ScrollableContainer)
        history.mount(ChatMessage("tool", f"{tool_name}: {content}"))
        history.scroll_end()

    def _start_stream(self) -> None:
        """Inicia uma mensagem de streaming."""
        self.is_streaming = True
        self.current_stream_content = ""
        history = self.query_one("#chat-history", ScrollableContainer)
        self.stream_message_widget = Static("[bold cyan]hatcli:[/bold cyan]\n")
        history.mount(self.stream_message_widget)
        history.scroll_end()

    def _stream_chunk(self, chunk: str) -> None:
        """Adiciona um chunk ao streaming atual."""
        if not self.is_streaming or self.stream_message_widget is None:
            return
        self.current_stream_content += chunk
        self.stream_message_widget.update(
            f"[bold cyan]hatcli:[/bold cyan]\n{self.current_stream_content}"
        )
        self.stream_message_widget.scroll_end()

    def _end_stream(self) -> None:
        """Finaliza o streaming."""
        self.is_streaming = False
        self.stream_message_widget = None

    # ------------------------------------------------------------------ #
    # Eventos
    # ------------------------------------------------------------------ #
    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "message-input":
            self._process_message(event.value)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "send-button":
            input_widget = self.query_one("#message-input", Input)
            self._process_message(input_widget.value)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle selection in sidebar lists."""
        widget = event.item.query_one(Label)
        name = widget.renderable if hasattr(widget, "renderable") else str(widget)
        list_id = event.list_view.id

        if list_id == "session-list":
            self._load_session(name)
        elif list_id == "skill-list":
            input_widget = self.query_one("#message-input", Input)
            input_widget.value = f"/skill {name} "
            input_widget.focus()
        elif list_id == "agent-list":
            input_widget = self.query_one("#message-input", Input)
            input_widget.value = f"/agent {name} "
            input_widget.focus()

    # ------------------------------------------------------------------ #
    # Processamento de mensagem
    # ------------------------------------------------------------------ #
    def _process_message(self, user_text: str) -> None:
        if not user_text.strip():
            return

        input_widget = self.query_one("#message-input", Input)
        input_widget.value = ""

        # Processa contexto @arquivo
        processed_text, refs = inject_context(user_text)
        for ref in refs:
            if ref.error:
                self._add_system_message(f"Aviso: {ref.error}")

        self._add_user_message(user_text)
        self.messages.append(LLMMessage(role="user", content=processed_text))
        self._update_status_bar()

        # Executa a chamada ao LLM (assíncrono)
        asyncio.create_task(self._run_llm_turn())

    async def _run_llm_turn(self) -> None:
        """Executa uma conversa completa com o LLM (com loop de tools)."""
        max_tool_iterations = 10
        for iteration in range(max_tool_iterations):
            tools = self._build_tools()
            try:
                response = self.provider.chat(self.messages, tools=tools)
            except Exception as exc:
                self._add_system_message(f"Erro do provedor: {exc}")
                return

            if not response.tool_calls:
                # Resposta final - streaming ou direto
                content = response.content
                if content:
                    self._start_stream()
                    # Simula streaming para visual
                    for i in range(0, len(content), 20):
                        chunk = content[i : i + 20]
                        self._stream_chunk(chunk)
                        await asyncio.sleep(0.01)
                    self._end_stream()
                self.messages.append(LLMMessage(role="assistant", content=content or ""))
                self._save_session()
                return

            # Tem tool calls - executa
            self.messages.append(
                LLMMessage(
                    role="assistant",
                    content=response.content,
                    tool_calls=response.tool_calls,
                )
            )

            for tc in response.tool_calls:
                name = tc.get("name") or ""
                widget = ToolCallWidget(name)
                self.tool_widgets[name] = widget
                tools_panel = self.query_one("#tools-list", ScrollableContainer)
                tools_panel.mount(widget)
                self.query_one("#tools-panel").add_class("visible")

                # Segurança para shell
                if name == "run_shell":
                    command = tc.get("arguments", {}).get("command", "")
                    bloqueado, motivo = security_policy.check(command)
                    if bloqueado:
                        widget.update_status("bloqueado", motivo)
                        self.messages.append(
                            LLMMessage(
                                role="tool",
                                content=f"ERRO de segurança: {motivo}",
                                tool_call_id=tc.get("id"),
                            )
                        )
                        continue

                widget.update_status("executando")
                await asyncio.sleep(0.1)

                if name.startswith("skill_"):
                    resultado = skill_registry.run_tool(name, tc.get("arguments", {}))
                else:
                    resultado = execute_tool(name, tc.get("arguments", {}))

                widget.update_status("ok", str(resultado)[:100])
                self.messages.append(
                    LLMMessage(
                        role="tool",
                        content=str(resultado),
                        tool_call_id=tc.get("id"),
                    )
                )

            # Loop continua para próxima iteração com resultados das tools

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _build_tools(self) -> list[LLMTool]:
        all_defs = list(TOOL_DEFS)
        all_defs.extend(skill_registry.to_tool_defs())
        return self.provider.build_tools(all_defs)

    def _save_session(self) -> None:
        if self.session_name:
            save_session(self.session_name, self.messages)

    def _load_session(self, name: str) -> None:
        loaded = load_session(name)
        if loaded:
            self.messages = loaded
            self.session_name = name
            self._refresh_chat()
            self._update_status_bar()
        else:
            self.session_name = name
            self.messages = [
                LLMMessage(
                    role="system",
                    content=CONFIG.system_prompt
                    or "Você é a hatcli, uma ferramenta de programação útil, direta e em português.",
                )
            ]
            self._refresh_chat()

    def _refresh_chat(self) -> None:
        history = self.query_one("#chat-history", ScrollableContainer)
        history.remove_children()
        for msg in self.messages:
            if msg.role == "system":
                continue
            history.mount(ChatMessage(msg.role, msg.content or ""))
        history.scroll_end()

    # ------------------------------------------------------------------ #
    # Ações (bindings)
    # ------------------------------------------------------------------ #
    def action_new_session(self) -> None:
        nome = f"sessao_{len(list_sessions()) + 1}"
        self.session_name = nome
        self.messages = [
            LLMMessage(
                role="system",
                content=CONFIG.system_prompt
                or "Você é a hatcli, uma ferramenta de programação útil, direta e em português.",
            )
        ]
        self._refresh_chat()
        self._update_status_bar()
        self._load_sessions()
        self._add_system_message(f"Nova sessão '{nome}' iniciada.")

    def action_save_session(self) -> None:
        if not self.session_name:
            self.action_new_session()
        save_session(self.session_name, self.messages)
        self._load_sessions()
        self._add_system_message(f"Sessão '{self.session_name}' salva.")

    def action_clear(self) -> None:
        history = self.query_one("#chat-history", ScrollableContainer)
        history.remove_children()
        self.messages = [
            LLMMessage(
                role="system",
                content=CONFIG.system_prompt
                or "Você é a hatcli, uma ferramenta de programação útil, direta e em português.",
            )
        ]
        self._add_system_message("Conversa limpa.")

    def action_toggle_theme(self) -> None:
        self.theme = "textual-dark" if self.theme == "textual-light" else "textual-light"

    def action_toggle_tools(self) -> None:
        panel = self.query_one("#tools-panel")
        panel.toggle_class("visible")

    def action_send_message(self) -> None:
        input_widget = self.query_one("#message-input", Input)
        self._process_message(input_widget.value)
        input_widget.value = ""

    def action_focus_next(self) -> None:
        self.focus_next()
