"""Motor de conversa da hatcli.

Orquestra: provedor LLM -> ferramentas nativas -> skills -> agentes -> resposta.
Inclui suporte a contexto via @arquivo e validacao de seguranca para comandos shell.
"""

from __future__ import annotations

import json
import re
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt

from .config import CONFIG
from .provider import get_provider, LLMMessage, LLMTool
from .tools import TOOL_DEFS, execute_tool, NATIVE_TOOLS
from .security import security_policy
from .context import inject_context
from .skills import builtin as _builtin_skills  # noqa: F401  registra skills built-in
from .skills import git_skills as _git_skills  # noqa: F401  registra skills de Git
from .skills import fundskills as _fundskills  # noqa: F401  registra FundSkills
from .skills import superpowers as _superpowers  # noqa: F401  registra Superpowers
from .skills import skill_creator as _skill_creator  # noqa: F401  registra Skill Creator
from .skills import pdi_energia_skills as _pdi_energia_skills  # noqa: F401  registra skills PDI Energia
from .skills.registry import skill_registry
from .agents import builtin as _builtin_agents  # noqa: F401  registra agentes built-in
from .agents.registry import agent_registry
from .session import list_sessions, save_session, load_session, delete_session, SESSIONS_DIR
from .models.registry import model_registry
from .models.rag import get_rag

console = Console()


class HatChat:
    def __init__(
        self,
        provider=None,
        system_prompt: Optional[str] = None,
        session_name: Optional[str] = None,
        custom_model_name: Optional[str] = None,
    ) -> None:
        self.provider = provider or get_provider(CONFIG)
        self.custom_model_name = custom_model_name
        self.custom_model = None
        self.rag = None

        # Se um modelo customizado foi especificado, carrega suas configurações
        if custom_model_name:
            self.custom_model = model_registry.get(custom_model_name)
            if self.custom_model:
                system_prompt = self.custom_model.build_system_prompt()
                self.rag = get_rag(custom_model_name)

        self.system_prompt = system_prompt or CONFIG.system_prompt or (
            "Você é a hatcli, uma ferramenta de programação útil, direta e em português. "
            "Use as ferramentas disponíveis quando precisar executar comandos, ler/escrever "
            "arquivos ou buscar informações. Responda sempre em português do Brasil."
        )
        self.session_name = session_name
        if session_name:
            loaded = load_session(session_name)
            if loaded:
                self.messages = loaded
            else:
                self.messages = [LLMMessage(role="system", content=self.system_prompt)]
        else:
            self.messages: list[LLMMessage] = [LLMMessage(role="system", content=self.system_prompt)]

    def save(self) -> None:
        if self.session_name:
            save_session(self.session_name, self.messages)

    # ------------------------------------------------------------------ #
    def _build_tools(self) -> list[LLMTool]:
        """Junta tools nativas + skills expostas como tools.

        Se um modelo customizado estiver ativo, apenas suas skills habilitadas
        são expostas.
        """
        all_defs = list(TOOL_DEFS)

        if self.custom_model and self.custom_model.config.enabled_skills:
            # Filtra apenas as skills permitidas pelo modelo customizado
            skill_names = set(self.custom_model.config.enabled_skills)
            for skill in skill_registry.list():
                if f"skill_{skill.name}" in {f"skill_{s}" for s in skill_names}:
                    all_defs.append({
                        "name": f"skill_{skill.name}",
                        "description": skill.description,
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "args": {"type": "string", "description": "Argumentos texto para a skill"},
                            },
                            "required": ["args"],
                        },
                    })
        else:
            all_defs.extend(skill_registry.to_tool_defs())

        return self.provider.build_tools(all_defs)

    def _get_rag_context(self, user_text: str) -> str:
        """Retorna o contexto RAG relevante para a consulta do usuário."""
        if self.rag:
            return self.rag.get_context(user_text, top_k=5, max_chars=3000)
        return ""

    def ask(self, user_text: str) -> str:
        """Envia uma mensagem única e retorna a resposta (com execução de tools)."""
        # Processa contexto @arquivo
        processed_text, refs = inject_context(user_text)
        for ref in refs:
            if ref.error:
                console.print(f"[yellow]Aviso:[/yellow] {ref.error}")

        # Busca contexto RAG se houver
        rag_context = self._get_rag_context(user_text)
        if rag_context:
            processed_text = (
                f"{processed_text}\n\n--- CONTEXTO RAG (informações relevantes encontradas) ---\n"
                f"{rag_context}\n--- FIM DO CONTEXTO RAG ---"
            )

        self.messages.append(LLMMessage(role="user", content=processed_text))
        tools = self._build_tools()
        response = self.provider.chat(self.messages, tools=tools)
        final = self._run_tool_loop(response)
        self.messages.append(LLMMessage(role="assistant", content=final))
        self.save()
        return final

    # ------------------------------------------------------------------ #
    def _build_tools(self) -> list[LLMTool]:
        """Junta tools nativas + skills expostas como tools."""
        all_defs = list(TOOL_DEFS)
        all_defs.extend(skill_registry.to_tool_defs())
        return self.provider.build_tools(all_defs)

    def _handle_tool_call(self, tool_call: dict) -> str:
        name = tool_call.get("name") or tool_call.get("id") or ""
        raw_args = tool_call.get("arguments", {})
        if isinstance(raw_args, str):
            try:
                raw_args = json.loads(raw_args)
            except Exception:
                raw_args = {"args": raw_args}

        # Seguranca: bloquear comandos shell perigosos
        if name == "run_shell":
            command = raw_args.get("command", "")
            bloqueado, motivo = security_policy.check(command)
            if bloqueado:
                return (
                    f"ERRO de seguranca: comando bloqueado pela política de segurança.\n"
                    f"Motivo: {motivo}\n"
                    f"Comando: {command}"
                )

        # Se for uma skill exposta como tool_*
        if name.startswith("skill_"):
            return skill_registry.run_tool(name, raw_args)

        # Tool nativa
        return execute_tool(name, raw_args)

    def _run_tool_loop(self, response) -> str:
        """Executa tool calls solicitados pelo modelo e retorna o conteúdo final."""
        if not response.tool_calls:
            return response.content

        self.messages.append(
            LLMMessage(role="assistant", content=response.content, tool_calls=response.tool_calls)
        )

        for tc in response.tool_calls:
            name = tc.get("name") or ""
            console.print(f"[dim italic]> executando {name}...[/dim italic]")
            resultado = self._handle_tool_call(tc)
            self.messages.append(
                LLMMessage(
                    role="tool",
                    content=str(resultado),
                    tool_call_id=tc.get("id"),
                )
            )

        tools = self._build_tools()
        response2 = self.provider.chat(self.messages, tools=tools)
        if response2.tool_calls:
            return self._run_tool_loop(response2)
        return response2.content

    def ask(self, user_text: str) -> str:
        """Envia uma mensagem única e retorna a resposta (com execução de tools)."""
        # Processa contexto @arquivo
        processed_text, refs = inject_context(user_text)
        if refs:
            for ref in refs:
                if ref.error:
                    console.print(f"[yellow]Aviso:[/yellow] {ref.error}")

        self.messages.append(LLMMessage(role="user", content=processed_text))
        tools = self._build_tools()
        response = self.provider.chat(self.messages, tools=tools)
        final = self._run_tool_loop(response)
        self.messages.append(LLMMessage(role="assistant", content=final))
        self.save()
        return final

    def run_agent(self, agent_name: str, user_text: str) -> str:
        """Executa um agente pelo nome."""
        result = agent_registry.run(agent_name, user_text)
        if result.ok:
            return result.output
        return f"ERRO no agente '{agent_name}': {result.error or 'erro desconhecido'}"

    def run_skill(self, skill_name: str, args: str) -> str:
        """Executa uma skill pelo nome."""
        result = skill_registry.run(skill_name, args)
        if result.ok:
            return result.output
        return f"ERRO na skill '{skill_name}': {result.error or 'erro desconhecido'}"

    def interactive(self) -> None:
        """Loop interativo no terminal."""
        console.print(Panel.fit(
            "[bold]hatcli[/bold] - modo interativo\n"
            "Digite sua mensagem. Comandos especiais:\n"
            "  /agent <nome> <msg>    - executa um agente\n"
            "  /skill <nome> <args>   - executa uma skill\n"
            "  /session <sub> <nome>  - gerencia sessoes (novo|usar|list|salvar|deletar)\n"
            "  /list agents           - lista agentes\n"
            "  /list skills           - lista skills\n"
            "  /list sessions         - lista sessoes salvas\n"
            "  @arquivo.ext           - inclui o conteúdo de um arquivo na conversa\n"
            "  /sair ou /exit         - encerra",
            title="hatcli",
            border_style="cyan",
        ))

        while True:
            try:
                user_text = Prompt.ask("\n[bold green]você[/bold green]")
            except (EOFError, KeyboardInterrupt):
                console.print("\nAté mais!")
                break

            if not user_text.strip():
                continue
            if user_text.strip() in {"/sair", "/exit", "/quit"}:
                console.print("Até mais!")
                break

            if user_text.startswith("/list agents"):
                self._list_agents()
                continue
            if user_text.startswith("/list skills"):
                self._list_skills()
                continue
            if user_text.startswith("/list sessions") or user_text.startswith("/sessions"):
                self._list_sessions_cmd()
                continue
            if user_text.startswith("/session "):
                self._handle_session_cmd(user_text[len("/session "):].strip())
                continue

            if user_text.startswith("/agent "):
                partes = user_text[len("/agent "):].split(" ", 1)
                nome = partes[0]
                msg = partes[1] if len(partes) > 1 else ""
                resposta = self.run_agent(nome, msg)
                console.print(Panel(Markdown(resposta), title=f"agente: {nome}", border_style="magenta"))
                continue

            if user_text.startswith("/skill "):
                partes = user_text[len("/skill "):].split(" ", 1)
                nome = partes[0]
                args = partes[1] if len(partes) > 1 else ""
                resposta = self.run_skill(nome, args)
                console.print(Panel(Markdown(resposta), title=f"skill: {nome}", border_style="yellow"))
                continue

            try:
                resposta = self.ask(user_text)
                console.print(Panel(Markdown(resposta), title="hatcli", border_style="cyan"))
            except Exception as exc:  # pragma: no cover
                console.print(f"[bold red]ERRO:[/bold red] {exc}")

    # ------------------------------------------------------------------ #
    def _list_agents(self) -> None:
        from rich.table import Table
        tabela = Table(title="Agentes disponíveis")
        tabela.add_column("Nome", style="cyan")
        tabela.add_column("Descrição", style="white")
        for a in agent_registry.list():
            tabela.add_row(a.name, a.description)
        console.print(tabela)

    def _list_skills(self) -> None:
        from rich.table import Table
        tabela = Table(title="Skills disponíveis")
        tabela.add_column("Nome", style="cyan")
        tabela.add_column("Descrição", style="white")
        for s in skill_registry.list():
            tabela.add_row(s.name, s.description)
        console.print(tabela)

    def _list_sessions_cmd(self) -> None:
        nomes = list_sessions()
        if not nomes:
            console.print("[dim]Nenhuma sessão salva.[/dim]")
            return
        from rich.table import Table
        tabela = Table(title="Sessões salvas")
        tabela.add_column("Nome", style="cyan")
        for n in nomes:
            tabela.add_row(n)
        console.print(tabela)

    def _handle_session_cmd(self, args: str) -> None:
        partes = args.split(" ", 1)
        comando = partes[0]
        nome = partes[1] if len(partes) > 1 else ""

        if comando == "list":
            self._list_sessions_cmd()
        elif comando == "usar":
            if not nome:
                console.print("[bold red]Uso:[/bold red] /session usar <nome>")
                return
            carregadas = load_session(nome)
            if carregadas:
                self.messages = carregadas
                self.session_name = nome
                console.print(f"[green]Sessão '{nome}' carregada ({len(carregadas)} mensagens).[/green]")
            else:
                console.print(f"[yellow]Sessão '{nome}' não encontrada. Uma nova será criada ao enviar mensagens.[/yellow]")
                self.session_name = nome
                self.messages = [LLMMessage(role="system", content=self.system_prompt)]
        elif comando == "novo":
            if not nome:
                console.print("[bold red]Uso:[/bold red] /session novo <nome>")
                return
            self.session_name = nome
            self.messages = [LLMMessage(role="system", content=self.system_prompt)]
            console.print(f"[green]Nova sessão '{nome}' iniciada.[/green]")
        elif comando == "salvar":
            if not self.session_name:
                console.print("[bold red]Nenhuma sessão ativa. Use /session novo <nome>.[/bold red]")
                return
            save_session(self.session_name, self.messages)
            console.print(f"[green]Sessão '{self.session_name}' salva.[/green]")
        elif comando == "deletar":
            if not nome:
                console.print("[bold red]Uso:[/bold red] /session deletar <nome>")
                return
            if delete_session(nome):
                console.print(f"[green]Sessão '{nome}' deletada.[/green]")
                if self.session_name == nome:
                    self.session_name = None
                    self.messages = [LLMMessage(role="system", content=self.system_prompt)]
            else:
                console.print(f"[yellow]Sessão '{nome}' não encontrada.[/yellow]")
        else:
            console.print("[bold red]Comando de sessão desconhecido.[/bold red]")
            console.print("Subcomandos: list | usar <nome> | novo <nome> | salvar | deletar <nome>")
