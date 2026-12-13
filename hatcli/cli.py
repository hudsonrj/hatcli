"""Interface de linha de comando da hatcli."""

from __future__ import annotations

import json
import os
from typing import Optional
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from rich.prompt import Prompt, Confirm

from .config import CONFIG
from .provider import get_provider
from .chat import HatChat
from .skills import skill_registry
from .agents import agent_registry
from .plugins import load_skills_from_folder, load_agents_from_folder
from .session import list_sessions, SESSIONS_DIR
from .models.registry import model_registry
from .models.builder import ModelBuilder, list_available_base_models
from .models.rag import get_rag

# garante que built-ins estejam registrados
from .skills import builtin as _skills_builtin  # noqa: F401
from .agents import builtin as _agents_builtin  # noqa: F401

def _default_callback(ctx: typer.Context) -> None:
    """Callback executado quando nenhum comando é fornecido: abre a TUI por padrão."""
    if ctx.invoked_subcommand is None:
        from .tui.app import HatTUIApp

        hat_tui = HatTUIApp()
        hat_tui.run()
        raise typer.Exit()


app = typer.Typer(
    name="hatcli",
    help="hatcli - sua própria ferramenta de programação com suporte a skills e agentes.",
    rich_markup_mode="rich",
    invoke_without_command=True,
    callback=_default_callback,
)
console = Console()


def _chat(session_name: Optional[str] = None) -> HatChat:
    return HatChat(session_name=session_name)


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
def chat(
    sessao: Optional[str] = typer.Option(None, "--sessao", "-s", help="Nome da sessão para carregar/criar"),
    modelo: Optional[str] = typer.Option(None, "--model", "-m", help="Nome do modelo customizado para usar"),
) -> None:
    """Modo interativo de conversa com a hatcli."""
    problemas = CONFIG.validate()
    if problemas:
        console.print("[bold yellow]Aviso:[/bold yellow] configure pelo menos um provedor LLM (.env).")
        for p in problemas:
            console.print(f"  - {p}")
    _chat(session_name=sessao, custom_model_name=modelo).interactive()


# ------------------------------------------------------------------ #
# Skill group
# ------------------------------------------------------------------ #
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


app.add_typer(skill_app)


# ------------------------------------------------------------------ #
# Agent group
# ------------------------------------------------------------------ #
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


app.add_typer(agent_app)


# ------------------------------------------------------------------ #
# Session group
# ------------------------------------------------------------------ #
session_app = typer.Typer(name="session", help="Gerenciar sessões de conversa.")


@session_app.command("list")
def session_list() -> None:
    """Lista sessões salvas."""
    nomes = list_sessions()
    if not nomes:
        console.print("[dim]Nenhuma sessão salva.[/dim]")
        return
    tabela = Table(title="Sessões salvas")
    tabela.add_column("Nome", style="cyan")
    for n in nomes:
        tabela.add_row(n)
    console.print(tabela)


@session_app.command("deletar")
def session_delete(
    nome: str = typer.Argument(..., help="Nome da sessão para deletar"),
) -> None:
    """Deleta uma sessão salva."""
    from .session import delete_session
    if delete_session(nome):
        console.print(f"[green]Sessão '{nome}' deletada.[/green]")
    else:
        console.print(f"[yellow]Sessão '{nome}' não encontrada.[/yellow]")


app.add_typer(session_app)


# ------------------------------------------------------------------ #
# Model group - Modelos Customizados
# ------------------------------------------------------------------ #
model_app = typer.Typer(name="model", help="Gerenciar modelos customizados especializados.")


@model_app.command("list")
def model_list() -> None:
    """Lista todos os modelos customizados."""
    modelos = model_registry.list()
    if not modelos:
        console.print("[dim]Nenhum modelo customizado encontrado.[/dim]")
        console.print("Use 'hatcli model create' para criar um.")
        return
    tabela = Table(title="Modelos Customizados")
    tabela.add_column("Nome", style="cyan")
    tabela.add_column("Modelo Base", style="white")
    tabela.add_column("Descrição", style="white")
    tabela.add_column("Skills", style="green")
    tabela.add_column("RAG", style="yellow")
    for m in modelos:
        skills = ", ".join(m.config.enabled_skills[:3])
        if len(m.config.enabled_skills) > 3:
            skills += "..."
        # Verifica se existe índice RAG salvo em disco
        rag_path = Path("models_custom/rag") / f"{m.name}.json"
        rag = "✓" if rag_path.exists() else "–"
        tabela.add_row(m.name, m.config.base_model, m.description, skills, rag)
    console.print(tabela)


@model_app.command("create")
def model_create(
    nome: str = typer.Argument(..., help="Nome do modelo customizado"),
    descricao: str = typer.Argument("", help="Descrição do modelo"),
    base: str = typer.Option("llama3.2:1b", "--base", "-b", help="Modelo base"),
) -> None:
    """Cria um novo modelo customizado (modo interativo)."""
    if model_registry.exists(nome):
        console.print(f"[bold red]ERRO:[/bold red] O modelo '{nome}' já existe.")
        raise typer.Exit(1)

    if not descricao:
        descricao = Prompt.ask("Descrição do modelo")

    console.print(f"\n[bold]Criando modelo '{nome}'[/bold]")
    console.print(f"Modelo base: {base}")

    # Pergunta sobre system prompt
    usar_padrao = Confirm.ask("Usar system prompt padrão para este modelo?", default=True)
    if usar_padrao:
        system_prompt = f"""Você é um especialista em {descricao}. 
Responda sempre em português do Brasil, seja direto, prático e utilize as skills disponíveis quando necessário."""
    else:
        system_prompt = Prompt.ask("System prompt personalizado")

    builder = ModelBuilder()
    builder.set_basic_info(nome, descricao, base)
    builder.set_system_prompt(system_prompt)

    # Adicionar regras
    adicionar_regras = Confirm.ask("Adicionar regras de comportamento?", default=False)
    if adicionar_regras:
        while True:
            regra = Prompt.ask("Regra (deixe vazio para finalizar)", default="")
            if not regra:
                break
            builder.add_rule(regra)

    # Adicionar skills
    adicionar_skills = Confirm.ask("Adicionar skills específicas?", default=False)
    if adicionar_skills:
        console.print("Skills disponíveis: " + ", ".join(s.name for s in skill_registry.list()))
        while True:
            skill = Prompt.ask("Nome da skill (deixe vazio para finalizar)", default="")
            if not skill:
                break
            builder.add_skill(skill)

    # Adicionar arquivos de contexto
    adicionar_contexto = Confirm.ask("Adicionar arquivos de contexto?", default=False)
    if adicionar_contexto:
        while True:
            caminho = Prompt.ask("Caminho do arquivo (deixe vazio para finalizar)", default="")
            if not caminho:
                break
            builder.add_context_file(caminho)
        builder.load_context_files()

    builder.build()
    console.print(f"\n[green]✓ Modelo '{nome}' criado com sucesso![/green]")
    console.print(f"Use 'hatcli chat --model {nome}' para conversar com este modelo especializado.")


@model_app.command("use")
def model_use(
    nome: str = typer.Argument(..., help="Nome do modelo customizado"),
    mensagem: str = typer.Argument("", help="Mensagem para enviar ao modelo"),
) -> None:
    """Usa um modelo customizado para responder uma mensagem."""
    modelo = model_registry.get(nome)
    if not modelo:
        console.print(f"[bold red]ERRO:[/bold red] Modelo '{nome}' não encontrado.")
        console.print("Use 'hatcli model list' para ver os disponíveis.")
        raise typer.Exit(1)

    # Carrega RAG do disco se existir
    from .models.rag import LightRAG, set_rag
    rag_path = Path("models_custom/rag") / f"{nome}.json"
    if rag_path.exists():
        rag = LightRAG.load(str(rag_path))
        set_rag(nome, rag)

    chat = HatChat(custom_model_name=nome)
    if mensagem:
        resposta = chat.ask(mensagem)
        console.print(Panel(Markdown(resposta), title=f"modelo: {nome}", border_style="cyan"))
    else:
        console.print(f"Modelo '{nome}' carregado. Use 'hatcli chat --model {nome}' para conversar interativamente.")


@model_app.command("delete")
def model_delete(
    nome: str = typer.Argument(..., help="Nome do modelo para deletar"),
) -> None:
    """Deleta um modelo customizado."""
    if model_registry.delete(nome):
        console.print(f"[green]Modelo '{nome}' deletado.[/green]")
    else:
        console.print(f"[yellow]Modelo '{nome}' não encontrado.[/yellow]")


@model_app.command("export")
def model_export(
    nome: str = typer.Argument(..., help="Nome do modelo"),
    destino: str = typer.Argument(..., help="Caminho do arquivo de exportação"),
) -> None:
    """Exporta um modelo customizado para um arquivo JSON."""
    modelo = model_registry.get(nome)
    if not modelo:
        console.print(f"[bold red]ERRO:[/bold red] Modelo '{nome}' não encontrado.")
        raise typer.Exit(1)
    modelo.config.save_to_file(Path(destino))
    console.print(f"[green]Modelo '{nome}' exportado para '{destino}'[/green]")


@model_app.command("import")
def model_import(
    origem: str = typer.Argument(..., help="Caminho do arquivo JSON do modelo"),
) -> None:
    """Importa um modelo customizado de um arquivo JSON."""
    from .models.builder import ModelBuilder
    try:
        config = ModelBuilder.import_from(origem)
        console.print(f"[green]Modelo '{config.name}' importado com sucesso![/green]")
    except Exception as exc:
        console.print(f"[bold red]ERRO:[/bold red] Falha ao importar: {exc}")
        raise typer.Exit(1)


@model_app.command("rag-add")
def model_rag_add(
    nome: str = typer.Argument(..., help="Nome do modelo customizado"),
    caminho: str = typer.Argument(..., help="Caminho do arquivo ou diretório para indexar"),
) -> None:
    """Adiciona documentos ao índice RAG de um modelo customizado."""
    from .models.rag import LightRAG, set_rag
    modelo = model_registry.get(nome)
    if not modelo:
        console.print(f"[bold red]ERRO:[/bold red] Modelo '{nome}' não encontrado.")
        raise typer.Exit(1)

    rag = get_rag(nome) or LightRAG(name=nome)
    p = Path(caminho)
    if p.is_file():
        total = rag.add_file(caminho)
    elif p.is_dir():
        total = rag.add_directory(caminho)
    else:
        console.print(f"[bold red]ERRO:[/bold red] Caminho não encontrado: {caminho}")
        raise typer.Exit(1)

    # Salva RAG em disco para persistir entre processos
    rag_path = Path("models_custom/rag") / f"{nome}.json"
    rag.save(str(rag_path))
    set_rag(nome, rag)
    console.print(f"[green]✓ {total} chunk(s) adicionado(s) ao RAG do modelo '{nome}' (salvo em disco).[/green]")


app.add_typer(model_app)


# ------------------------------------------------------------------ #
# Config
# ------------------------------------------------------------------ #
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
    tabela.add_row("google_api_key", "configurada" if CONFIG.google_api_key else "não")
    tabela.add_row("sessions_dir", str(SESSIONS_DIR))
    console.print(tabela)


@app.command()
def config_setup() -> None:
    """Configuração interativa da hatcli (cria/atualiza o arquivo .env)."""
    env_path = Path(".env")
    exemplo_path = Path(".env.example")

    valores: dict[str, str] = {}

    console.print(Panel.fit("[bold]Configuração interativa da hatcli[/bold]", border_style="cyan"))

    provedor = Prompt.ask(
        "Provedor LLM padrão",
        choices=["openai", "anthropic", "ollama"],
        default=CONFIG.provider or "openai",
    )
    valores["DEFAULT_PROVIDER"] = provedor

    if provedor == "openai":
        valores["OPENAI_API_KEY"] = Prompt.ask("OPENAI_API_KEY", password=True)
        valores["DEFAULT_MODEL"] = Prompt.ask("Modelo padrão", default="gpt-4o-mini")
    elif provedor == "anthropic":
        valores["ANTHROPIC_API_KEY"] = Prompt.ask("ANTHROPIC_API_KEY", password=True)
        valores["DEFAULT_MODEL"] = Prompt.ask("Modelo padrão", default="claude-3-haiku-20240307")
    else:
        valores["OLLAMA_BASE_URL"] = Prompt.ask("Ollama base URL", default="http://localhost:11434")
        valores["OLLAMA_MODEL"] = Prompt.ask("Modelo Ollama", default="llama3.2:1b")

    valores["MAX_TOKENS"] = Prompt.ask("Max tokens", default="4096")
    valores["TEMPERATURE"] = Prompt.ask("Temperature", default="0.7")

    linhas = [f"{k}={v}" for k, v in valores.items()]
    conteudo = "\n".join(linhas) + "\n"

    if Confirm.ask(f"Gravar configuração em '{env_path}'?", default=True):
        env_path.write_text(conteudo, encoding="utf-8")
        console.print(f"[green]Configuração gravada em {env_path}[/green]")
        console.print("[dim]Recarregue a hatcli para aplicar as mudanças.[/dim]")


# ------------------------------------------------------------------ #
# Doctor
# ------------------------------------------------------------------ #
@app.command()
def doctor() -> None:
    """Verifica a saúde da instalação da hatcli."""
    console.print(Panel.fit("[bold]hatcli doctor[/bold] - verificação de saúde", border_style="cyan"))

    problemas = 0

    # 1. Configuração
    console.print("\n[bold]1. Configuração[/bold]")
    cfg_problemas = CONFIG.validate()
    if cfg_problemas:
        problemas += len(cfg_problemas)
        for p in cfg_problemas:
            console.print(f"  [red]✗[/red] {p}")
    else:
        console.print("  [green]✓[/green] Configuração válida")

    # 2. Provedor
    console.print("\n[bold]2. Provedor LLM[/bold]")
    try:
        prov = get_provider(CONFIG)
        console.print(f"  [green]✓[/green] Provedor '{CONFIG.provider}' instanciado com sucesso")
    except Exception as exc:
        problemas += 1
        console.print(f"  [red]✗[/red] Falha ao instanciar provedor: {exc}")

    # 3. Skills
    console.print("\n[bold]3. Skills[/bold]")
    skills = skill_registry.list()
    console.print(f"  [green]✓[/green] {len(skills)} skill(s) registrada(s)")
    for s in skills:
        console.print(f"      - {s.name}: {s.description}")

    # 4. Agentes
    console.print("\n[bold]4. Agentes[/bold]")
    agentes = agent_registry.list()
    console.print(f"  [green]✓[/green] {len(agentes)} agente(s) registrado(s)")
    for a in agentes:
        console.print(f"      - {a.name}: {a.description}")

    # 5. Sessões
    console.print("\n[bold]5. Sessões[/bold]")
    sessoes = list_sessions()
    console.print(f"  [green]✓[/green] {len(sessoes)} sessão(ões) salva(s)")

    # 6. Git
    console.print("\n[bold]6. Git[/bold]")
    import subprocess
    try:
        resultado = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True)
        if resultado.returncode == 0:
            console.print("  [green]✓[/green] Repositório Git detectado")
        else:
            console.print("  [yellow]![/yellow] Não está dentro de um repositório Git")
    except FileNotFoundError:
        problemas += 1
        console.print("  [red]✗[/red] Git não encontrado no PATH")

    # Resumo
    console.print("\n" + "=" * 50)
    if problemas == 0:
        console.print("[bold green]Tudo OK! A hatcli está pronta para uso.[/bold green]")
    else:
        console.print(f"[bold red]{problemas} problema(s) encontrado(s).[/bold red]")


# ------------------------------------------------------------------ #
# Init
# ------------------------------------------------------------------ #
@app.command()
def init(
    nome: str = typer.Argument("meu-projeto", help="Nome do projeto a ser criado"),
) -> None:
    """Inicializa um novo projeto com estrutura padrão da hatcli."""
    from .tools import write_file, run_shell

    destino = Path(nome)
    if destino.exists():
        console.print(f"[bold red]ERRO:[/bold red] O diretório '{nome}' já existe.")
        raise typer.Exit(1)

    destino.mkdir(parents=True, exist_ok=True)

    # Estrutura de pastas
    (destino / "src").mkdir()
    (destino / "tests").mkdir()
    (destino / "docs").mkdir()
    (destino / "skills_custom").mkdir()
    (destino / "agents_custom").mkdir()

    # Arquivos
    write_file(str(destino / ".env.example"), """# Provedores de modelo
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GOOGLE_API_KEY=

# Modelo local (Ollama)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:1b

# Provedor padrão (openai | anthropic | ollama)
DEFAULT_PROVIDER=ollama

# Modelo padrão
DEFAULT_MODEL=llama3.2:1b

# Configurações
MAX_TOKENS=4096
TEMPERATURE=0.7
""")

    write_file(str(destino / ".gitignore"), """.venv/
.env
__pycache__/
*.pyc
*.pyo
*.egg-info/
.dist-info/
.build/
.coverage
.pytest_cache/
.tox/
.idea/
.vscode/
*.swp
*.swo
.DS_Store
.hatcli/
""")

    write_file(str(destino / "README.md"), f"""# {nome}

Projeto gerado pela hatcli.

## Uso

```bash
pip install -e .
hatcli chat
```
""")

    write_file(str(destino / "src" / "__init__.py"), '"""Pacote principal."""\n')
    write_file(str(destino / "src" / "main.py"), '''def hello():
    return "Olá do projeto gerado pela hatcli!"


if __name__ == "__main__":
    print(hello())
''')
    write_file(str(destino / "tests" / "__init__.py"), "")
    write_file(str(destino / "tests" / "test_main.py"), '''from src.main import hello


def test_hello():
    assert hello() == "Olá do projeto gerado pela hatcli!"
''')
    write_file(str(destino / "skills_custom" / "__init__.py"), "")
    write_file(str(destino / "agents_custom" / "__init__.py"), "")

    console.print(f"[green]Projeto '{nome}' criado com sucesso![/green]")
    console.print(f"  cd {nome}")
    console.print("  cp .env.example .env")
    console.print("  pip install -e .")
    console.print("  hatcli chat")


@app.command()
def tui() -> None:
    """Inicia a interface visual (TUI) profissional da hatcli."""
    from .tui.app import HatTUIApp

    app_tui = HatTUIApp()
    app_tui.run()


@app.command()
def version() -> None:
    """Mostra a versão da hatcli."""
    from . import __version__

    console.print(f"hatcli v{__version__}")


if __name__ == "__main__":
    app()
