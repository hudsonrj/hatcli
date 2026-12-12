"""Interface de linha de comando da hatcli."""

from __future__ import annotations

import json

import typer
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table

from .config import CONFIG
from .provider import get_provider
from .chat import HatChat
from .skills import skill_registry
from .agents import agent_registry

# garante que built-ins estejam registrados
from .skills import builtin as _skills_builtin  # noqa: F401
from .agents import builtin as _agents_builtin  # noqa: F401

app = typer.Typer(
    name="hatcli",
    help="hatcli - sua própria ferramenta de programação com suporte a skills e agentes.",
    rich_markup_mode="rich",
)
console = Console()


def _chat() -> HatChat:
    return HatChat()


@app.command()
def ask(
    mensagem: str = typer.Argument(..., help="Pergunta ou tarefa para a hatcli"),
) -> None:
    """Envia uma mensagem única para a hatcli."""
    problemas = CONFIG.validate()
    if problemas:
        console.print("[bold red]Configuração incompleta:[/bold red]")
        for p in problemas:
            console.print(f"  - {p}")
        raise typer.Exit(1)
    try:
        resposta = _chat().ask(mensagem)
        console.print(Panel(Markdown(resposta), title="hatcli", border_style="cyan"))
    except Exception as exc:  # pragma: no cover
        console.print(f"[bold red]ERRO:[/bold red] {exc}")
        raise typer.Exit(1)


@app.command()
def chat() -> None:
    """Modo interativo de conversa com a hatcli."""
    problemas = CONFIG.validate()
    if problemas:
        console.print("[bold yellow]Aviso:[/bold yellow] configure pelo menos um provedor LLM (.env).")
        for p in problemas:
            console.print(f"  - {p}")
    _chat().interactive()


skill_app = typer.Typer(name="skill", help="Gerenciar skills da hatcli.")


@skill_app.command("list")
def skill_list() -> None:
    """Lista todas as skills registradas."""
    tabela = Table(title="Skills disponíveis")
    tabela.add_column("Nome", style="cyan")
    tabela.add_column("Descrição", style="white")
    for s in skill_registry.list():
        tabela.add_row(s.name, s.description)
    console.print(tabela)


@skill_app.command("run")
def skill_run(
    nome: str = typer.Argument(..., help="Nome da skill"),
    args: str = typer.Argument("", help="Argumentos texto para a skill"),
) -> None:
    """Executa uma skill."""
    resposta = _chat().run_skill(nome, args)
    console.print(Panel(Markdown(resposta), title=f"skill: {nome}", border_style="yellow"))


agent_app = typer.Typer(name="agent", help="Gerenciar agentes da hatcli.")


@agent_app.command("list")
def agent_list() -> None:
    """Lista todos os agentes registrados."""
    tabela = Table(title="Agentes disponíveis")
    tabela.add_column("Nome", style="cyan")
    tabela.add_column("Descrição", style="white")
    for a in agent_registry.list():
        tabela.add_row(a.name, a.description)
    console.print(tabela)


@agent_app.command("run")
def agent_run(
    nome: str = typer.Argument(..., help="Nome do agente"),
    mensagem: str = typer.Argument(..., help="Mensagem para o agente"),
) -> None:
    """Executa um agente."""
    resposta = _chat().run_agent(nome, mensagem)
    console.print(Panel(Markdown(resposta), title=f"agente: {nome}", border_style="magenta"))


app.add_typer(skill_app)
app.add_typer(agent_app)


@app.command()
def config() -> None:
    """Mostra a configuração atual (sem expor segredos)."""
    tabela = Table(title="Configuração hatcli")
    tabela.add_column("Chave", style="cyan")
    tabela.add_column("Valor", style="white")
    tabela.add_row("provider", CONFIG.provider)
    tabela.add_row("model", CONFIG.model)
    tabela.add_row("ollama_base_url", CONFIG.ollama_base_url)
    tabela.add_row("ollama_model", CONFIG.ollama_model)
    tabela.add_row("max_tokens", str(CONFIG.max_tokens))
    tabela.add_row("temperature", str(CONFIG.temperature))
    tabela.add_row("openai_api_key", "configurada" if CONFIG.openai_api_key else "não")
    tabela.add_row("anthropic_api_key", "configurada" if CONFIG.anthropic_api_key else "não")
    console.print(tabela)


@app.command()
def version() -> None:
    """Mostra a versão da hatcli."""
    from . import __version__

    console.print(f"hatcli v{__version__}")


if __name__ == "__main__":
    app()
