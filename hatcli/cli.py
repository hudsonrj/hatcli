"""Interface de linha de comando."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.markdown import Markdown
from rich.markup import escape
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

from . import __version__, agent_skills, graph, paths, plugins, routines, ui
from .agents import agent_registry
from .agents import custom as custom_agents
from .chat import HatChat, ask_permission, console, run_turn
from .config import CONFIG, DEFAULT_MODELS, DEFAULT_OLLAMA_URL, HATKG_ALIASES, PROVIDERS, reload_config, save_user_env
from .engine import Engine
from .models.builder import ModelBuilder
from .models.rag import LightRAG, get_rag, set_rag
from .models.registry import check_name, model_registry
from .provider import ProviderError, get_provider
from .security import Permissions
from .session import delete_session, find_session, latest_session, list_infos, list_sessions, session_title
from .skills import skill_registry

app = typer.Typer(
    name="hatcli",
    help="hatcli - assistente de programação no terminal. Sem argumentos, abre a interface visual.",
    rich_markup_mode="rich",
    add_completion=True,
)


def _fail(message: str) -> None:
    console.print(f"[{ui.ERR}]✗ {escape(message)}[/]")
    raise typer.Exit(1)


def _require_config() -> None:
    """No primeiro uso, leva direto à configuração em vez de só reclamar."""
    problems = CONFIG.validate()
    if not problems:
        return
    for p in problems:
        console.print(f"[{ui.WARN}]! {p}[/]")
    if sys.stdin.isatty() and Confirm.ask("Configurar agora?", default=True):
        setup()
        if not CONFIG.validate():
            return
    _fail("Configuração incompleta. Rode 'hatcli setup'.")


def _table(title: str, columns: list[str], rows) -> None:
    table = Table(title=title, title_justify="left", border_style=ui.MUTED, header_style=f"bold {ui.ACCENT}")
    for column in columns:
        table.add_column(column, overflow="fold")
    for row in rows:
        table.add_row(*(escape(str(c)) for c in row))
    console.print(table)


MODE_CHOICES = ("plan", "ask", "edits", "auto")


def _resolve(session: Optional[str], continue_: bool, mode: str) -> tuple[Optional[str], str]:
    if mode and mode not in MODE_CHOICES:
        _fail(f"Modo inválido: {mode}. Use: {', '.join(MODE_CHOICES)}")
    if session:
        found = find_session(session)
        if not found:
            _fail(f"Nenhuma conversa corresponde a '{session}'. Veja: hatcli resume")
        session = found
    if continue_ and not session:
        session = latest_session()
        if not session:
            _fail("Nenhuma conversa anterior nesta pasta para continuar.")
    return session, mode


def _launch_tui(session: Optional[str] = None, expert: Optional[str] = None, mode: str = "") -> None:
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        _fail("A interface visual precisa de um terminal. Use: hatcli ask \"sua pergunta\"")
    _require_config()
    from .tui.app import HatTUIApp

    try:
        HatTUIApp(session_name=session, custom_model=expert, mode=mode).run()
    except (ProviderError, ValueError) as exc:
        _fail(str(exc))


def _version(value: bool) -> None:
    if value:
        console.print(f"hatcli v{__version__}")
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def _default(
    ctx: typer.Context,
    _v: bool = typer.Option(False, "--version", "-v", callback=_version, is_eager=True, help="Mostra a versão"),
    continue_: bool = typer.Option(False, "--continue", "-c", help="Continua a última conversa desta pasta"),
    resume: Optional[str] = typer.Option(None, "--resume", "-r", help="Retoma uma conversa pelo nome"),
    mode: str = typer.Option("", "--mode", help="plan | ask | edits | auto"),
    plan: bool = typer.Option(False, "--plan", help="Começa em modo plano (só lê e propõe)"),
    auto: bool = typer.Option(False, "--auto", help="Começa em execução automática"),
) -> None:
    plugins.load_all()
    if ctx.invoked_subcommand is None:
        session, chosen = _resolve(resume, continue_, "plan" if plan else "auto" if auto else mode)
        _launch_tui(session, None, chosen)


@app.command()
def resume(
    busca: Optional[str] = typer.Argument(None, help="Trecho do título, nome, número ou 'last'"),
    todas: bool = typer.Option(False, "--all", "-a", help="Lista conversas de todas as pastas"),
    mode: str = typer.Option("", "--mode", help="plan | ask | edits | auto"),
) -> None:
    """Escolhe uma conversa salva e retoma (como /resume)."""
    if busca:
        session, chosen = _resolve(busca, False, mode)
    else:
        infos = list_infos(None if todas else os.getcwd())
        if not infos:
            _fail("Nenhuma conversa salva" + ("." if todas else " nesta pasta. Use --all para ver as de outras pastas."))
        shown = infos[:20]
        for n, i in enumerate(shown, 1):
            where = f"  [dim]{i['cwd']}[/]" if todas else ""
            console.print(f"[bold]{n:>2}[/] {i['title'][:70]}  [dim]{i['ago']} · {i['turns']} pedido(s)[/]{where}")
        pick = typer.prompt("Número da conversa (enter cancela)", default="", show_default=False)
        if not pick.strip().isdigit() or not 1 <= int(pick) <= len(shown):
            raise typer.Exit()
        session, chosen = shown[int(pick) - 1]["name"], mode
        if chosen and chosen not in MODE_CHOICES:
            _fail(f"Modo inválido: {chosen}.")
    _launch_tui(session, None, chosen)


@app.command()
def tui(
    sessao: Optional[str] = typer.Option(None, "--sessao", "-s", help="Sessão para retomar"),
    modelo: Optional[str] = typer.Option(None, "--model", "-m", help="Especialista (modelo customizado)"),
    continuar: bool = typer.Option(False, "--continue", "-c", help="Continua a última conversa desta pasta"),
    mode: str = typer.Option("", "--mode", help="plan | ask | edits | auto"),
) -> None:
    """Abre a interface visual."""
    session, chosen = _resolve(sessao, continuar, mode)
    _launch_tui(session, modelo, chosen)


@app.command()
def chat(
    sessao: Optional[str] = typer.Option(None, "--sessao", "-s", help="Sessão para carregar/criar"),
    modelo: Optional[str] = typer.Option(None, "--model", "-m", help="Especialista (modelo customizado)"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Aprova comandos sem perguntar"),
    continuar: bool = typer.Option(False, "--continue", "-c", help="Continua a última conversa desta pasta"),
    mode: str = typer.Option("", "--mode", help="plan | ask | edits | auto"),
) -> None:
    """Conversa interativa em modo texto."""
    _require_config()
    session, chosen = _resolve(sessao, continuar, "auto" if yes else mode)
    try:
        permissions = Permissions("ask", ask_permission)
        HatChat(session_name=session, custom_model_name=modelo, permissions=permissions, mode=chosen).interactive()
    except (ProviderError, ValueError) as exc:
        _fail(str(exc))


def _one_shot(message: str, expert: Optional[str], model: Optional[str], yes: bool,
              agent: str = "", mode: str = "") -> None:
    _require_config()
    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    _, mode = _resolve(None, False, mode)
    default = "auto" if yes else "ask" if interactive else "readonly"
    permissions = Permissions(mode or default, ask_permission if interactive else None)
    try:
        engine = Engine(permissions=permissions, custom_model=expert, autosave=False)
        if model:
            engine.set_model(model)
        if sys.stdout.isatty():
            if not run_turn(engine, message, agent=agent):
                raise typer.Exit(1)
        else:  # saída limpa para pipes e scripts
            text = engine.run_agent(agent, message) if agent else engine.ask(message)
            print(text)
    except (ProviderError, ValueError) as exc:
        _fail(str(exc))


@app.command()
def ask(
    mensagem: str = typer.Argument("", help="Pergunta ou tarefa (aceita texto via pipe)"),
    expert: Optional[str] = typer.Option(None, "--expert", "-e", help="Especialista (modelo customizado)"),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Modelo do provedor"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Aprova comandos sem perguntar"),
    mode: str = typer.Option("", "--mode", help="plan | ask | edits | auto"),
) -> None:
    """Pergunta única. Ex.: git diff | hatcli ask "revise" """
    if not sys.stdin.isatty():
        piped = sys.stdin.read().strip()
        if piped:
            mensagem = f"{mensagem}\n\n```\n{piped}\n```".strip()
    if not mensagem:
        _fail("Informe a pergunta: hatcli ask \"...\"")
    _one_shot(mensagem, expert, model, yes, mode=mode)


# ------------------------------------------------------------ skills e agentes
skill_app = typer.Typer(help="Skills (ferramentas especializadas).", no_args_is_help=True)
agent_app = typer.Typer(help="Agentes especializados.", no_args_is_help=True)
session_app = typer.Typer(help="Conversas salvas.", no_args_is_help=True)
model_app = typer.Typer(help="Especialistas (modelos customizados).", no_args_is_help=True)
routine_app = typer.Typer(help="Rotinas: pedidos salvos, com passos paralelos e agendamento.", no_args_is_help=True)
graph_app = typer.Typer(help="Mapa do código (graft).", no_args_is_help=True)
app.add_typer(routine_app, name="routine")
app.add_typer(graph_app, name="graph")
app.add_typer(skill_app, name="skill")
app.add_typer(agent_app, name="agent")
app.add_typer(session_app, name="session")
app.add_typer(model_app, name="model")
org_app = typer.Typer(help="Especialistas da empresa: por empresa, área e assunto.", no_args_is_help=True)
org_area_app = typer.Typer(help="Áreas da empresa (financeiro, jurídico, RH…).", no_args_is_help=True)
org_topic_app = typer.Typer(help="Assuntos dentro de uma área.", no_args_is_help=True)
org_app.add_typer(org_area_app, name="area")
org_app.add_typer(org_topic_app, name="topic")
app.add_typer(org_app, name="org")
web_app = typer.Typer(help="Acesso à internet.", no_args_is_help=True)
app.add_typer(web_app, name="web")


@skill_app.command("list")
def skill_list() -> None:
    """Lista as skills."""
    _table("Skills", ["Nome", "Descrição"], [(s.name, s.description) for s in skill_registry.list()])
    found = list(agent_skills.discover().values())
    _table(f"Skills SKILL.md ({len(found)})", ["Nome", "Origem", "Descrição"],
           [(s.name, s.origin, s.description[:90]) for s in found])


@skill_app.command("search")
def skill_search(busca: str = typer.Argument(..., help="Palavras-chave, ex.: 'testes python'"),
                 todas: bool = typer.Option(False, "--all", "-a", help="Lista todas, sem filtrar")) -> None:
    """Busca nas skills SKILL.md (suas, de projeto e do pacote ECC)."""
    skills = agent_skills.discover()
    if todas:
        rows = [(s.name, s.origin, s.description[:90]) for s in skills.values()]
    else:
        words = [w for w in busca.lower().split() if len(w) > 2]
        scored = sorted(((sum(3 for w in words if w in s.name) + sum(1 for w in words if w in s.description.lower()), s)
                         for s in skills.values()), key=lambda item: (-item[0], item[1].name))
        rows = [(s.name, s.origin, s.description[:90]) for score, s in scored if score][:20]
    if not rows:
        console.print("Nenhuma skill encontrada.")
        return
    _table(f"Skills SKILL.md ({len(skills)} no total)", ["Nome", "Origem", "Descrição"], rows)


@skill_app.command("run")
def skill_run(nome: str, args: str = typer.Argument("", help="Argumentos da skill")) -> None:
    """Executa uma skill."""
    result = skill_registry.run(nome, args)
    if not result.ok:
        _fail(result.error or "erro desconhecido")
    console.print(Panel(Text(result.output), title=nome, title_align="left", border_style=ui.ACCENT))


@skill_app.command("import")
def skill_import(
    origem: str = typer.Argument(..., help="Pasta, URL git ou URL do GitHub (formato SKILL.md)"),
    force: bool = typer.Option(False, "--force", help="Sobrescreve skills de mesmo nome"),
) -> None:
    """Importa skills no padrão SKILL.md (as da Anthropic, do Claude Code ou de qualquer repositório)."""
    try:
        done, skipped = agent_skills.install(origem, force)
    except (ValueError, OSError) as exc:
        _fail(str(exc))
    for name in done:
        console.print(f"[{ui.OK}]✓[/] {escape(name)}")
    for reason in skipped:
        console.print(f"[{ui.WARN}]! {escape(reason)}[/]")
    if done:
        console.print(f"[{ui.MUTED}]Skills são instruções; revise antes de rodar scripts que venham com elas.[/]")
    elif not skipped:
        raise typer.Exit(1)


@skill_app.command("remove")
def skill_remove(nome: str) -> None:
    """Remove uma skill importada."""
    if not agent_skills.remove(nome):
        _fail(f"Skill importada '{nome}' não encontrada.")
    console.print(f"Skill '{nome}' removida.")


@agent_app.command("create")
def agent_create(
    nome: str,
    descricao: str = typer.Argument(..., help="O que o agente faz"),
    prompt: str = typer.Option("", "--prompt", "-p", help="System prompt (sem isso, o modelo escreve um)"),
    mode: str = typer.Option("", "--mode", help="plan | edits | auto: limite de permissão do agente"),
) -> None:
    """Cria um agente especialista (arquivo em ~/.hatcli/agents)."""
    try:
        if not prompt:
            _require_config()
            from .commands import draft_agent_prompt

            prompt = draft_agent_prompt(Engine(autosave=False), nome, descricao)
        file = custom_agents.create(nome, descricao, prompt, mode)
    except (ValueError, ProviderError) as exc:
        _fail(str(exc))
    console.print(f"[{ui.OK}]✓ Agente '{nome}' criado[/] em {escape(str(file))}\n  Use: hatcli agent run {nome} \"pedido\"")


@agent_app.command("delete")
def agent_delete(nome: str) -> None:
    """Apaga um agente criado por você."""
    if not custom_agents.delete(nome):
        _fail(f"'{nome}' não é um agente seu (os nativos não podem ser apagados).")
    console.print(f"Agente '{nome}' apagado.")


@agent_app.command("list")
def agent_list() -> None:
    """Lista os agentes."""
    _table("Agentes", ["Nome", "Descrição"], [(a.name, a.description) for a in agent_registry.list()])


@agent_app.command("run")
def agent_run(nome: str, mensagem: str,
              yes: bool = typer.Option(False, "--yes", "-y", help="Aprova comandos sem perguntar")) -> None:
    """Executa um agente."""
    if not agent_registry.get(nome):
        _fail(f"Agente não encontrado: {nome}")
    _one_shot(mensagem, None, None, yes, agent=nome)


@session_app.command("list")
def session_list() -> None:
    """Lista as conversas salvas."""
    names = list_sessions()
    if not names:
        console.print("Nenhuma sessão salva.")
        return
    _table("Sessões", ["Nome", "Começa com"], [(n, session_title(n)) for n in names])


@session_app.command("deletar")
def session_delete(nome: str) -> None:
    """Apaga uma conversa."""
    if not delete_session(nome):
        _fail(f"Sessão '{nome}' não encontrada.")
    console.print(f"Sessão '{nome}' apagada.")


# ------------------------------------------------------------ rotinas
@routine_app.command("list")
def routine_list() -> None:
    """Lista as rotinas."""
    _table("Rotinas", ["Nome", "Modo", "Passos", "Descrição"],
           [(r.name, r.mode, len(r.steps), r.description) for r in routines.discover().values()])


@routine_app.command("new")
def routine_new(
    nome: str,
    pedido: str = typer.Argument(..., help="O que a rotina pede ao modelo"),
    descricao: str = typer.Option("", "--descricao", "-d"),
    mode: str = typer.Option("plan", "--mode", help="plan (só lê) | edits | auto"),
) -> None:
    """Cria uma rotina. Edite o arquivo para ter vários passos e passos paralelos."""
    try:
        file = routines.create(nome, pedido, descricao, mode)
    except ValueError as exc:
        _fail(str(exc))
    console.print(f"[{ui.OK}]✓ Rotina '{nome}' criada[/] em {escape(str(file))}")


@routine_app.command("run")
def routine_run(nome: str, args: str = typer.Argument("", help="Substitui $ARGUMENTS")) -> None:
    """Executa uma rotina (no modo definido nela; 'ask' roda como somente leitura)."""
    _require_config()
    try:
        routine = routines.get(nome)
        mode = "readonly" if routine.mode == "ask" else routine.mode
        engine = Engine(permissions=Permissions(mode), autosave=False)
        result = routines.run(engine, nome, args)
    except (ValueError, ProviderError) as exc:
        _fail(str(exc))
    print(result)


@routine_app.command("schedule")
def routine_schedule(nome: str, quando: str = typer.Argument(..., help='cron de 5 campos, ex.: "0 8 * * 1-5"')) -> None:
    """Agenda a rotina no cron, para rodar nesta pasta."""
    try:
        routine = routines.get(nome)
        console.print(f"Vai rodar em [bold]{escape(str(Path.cwd()))}[/] no modo [bold]{routine.mode}[/], sem ninguém para aprovar.")
        if routine.mode != "plan" and not Confirm.ask("Confirmar?", default=False):
            raise typer.Exit(1)
        log = routines.schedule(nome, quando)
    except ValueError as exc:
        _fail(str(exc))
    console.print(f"[{ui.OK}]✓ Agendada.[/] Saída em {escape(log)}")


@routine_app.command("unschedule")
def routine_unschedule(nome: str) -> None:
    """Remove o agendamento."""
    try:
        found = routines.unschedule(nome)
    except ValueError as exc:
        _fail(str(exc))
    console.print("Agendamento removido." if found else "A rotina não estava agendada.")


# ------------------------------------------------------------ graft
@graph_app.command("install")
def graph_install() -> None:
    """Instala o graft (precisa do Node 20+)."""
    result = graph.install()
    if result.startswith("ERRO"):
        _fail(result)
    console.print(f"[{ui.OK}]✓[/] {result}")


@graph_app.command("build")
def graph_build() -> None:
    """Mapeia o projeto desta pasta."""
    result = graph.build()
    if result.startswith("ERRO"):
        _fail(result)
    console.print(escape(result))


@graph_app.command("ask")
def graph_ask(consulta: str) -> None:
    """Consulta o mapa do código."""
    print(graph.code_search(consulta))


@graph_app.command("map")
def graph_map() -> None:
    """Visão geral do projeto."""
    print(graph.code_map())


# ------------------------------------------------------------ especialistas
def _model_or_fail(name: str):
    model = model_registry.get(name)
    if not model:
        _fail(f"Modelo '{name}' não encontrado. Veja 'hatcli model list'.")
    return model


@model_app.command("list")
def model_list() -> None:
    """Lista os especialistas."""
    _table("Especialistas", ["Nome", "Modelo base", "RAG", "Descrição"],
           [(m.name, m.base_model, "✓" if get_rag(m.name) else "–", m.description) for m in model_registry.list()])


@model_app.command("create")
def model_create(
    nome: str,
    descricao: str = typer.Argument("", help="Descrição"),
    base: str = typer.Option("llama3.2:1b", "--base", "-b", help="Modelo base"),
) -> None:
    """Cria um especialista (assistente interativo)."""
    try:
        check_name(nome)
    except ValueError as exc:
        _fail(str(exc))
    if model_registry.exists(nome):
        _fail(f"O modelo '{nome}' já existe.")
    descricao = descricao or Prompt.ask("Descrição do especialista")
    builder = ModelBuilder().set_basic_info(nome, descricao, base)
    default_prompt = (f"Você é um especialista em {descricao}. Responda em português do Brasil, "
                      "de forma direta e prática.")
    builder.set_system_prompt(Prompt.ask("System prompt", default=default_prompt))
    while rule := Prompt.ask("Regra de comportamento (vazio encerra)", default=""):
        builder.add_rule(rule)
    while skill := Prompt.ask("Skill habilitada (vazio encerra)", default=""):
        if not skill_registry.get(skill):
            console.print(f"[{ui.WARN}]Skill desconhecida: {skill}[/]")
        builder.add_skill(skill)
    documents = []
    while document := Prompt.ask("Documento de referência (vazio encerra)", default=""):
        if Path(document).exists():
            documents.append(document)
        else:
            console.print(f"[{ui.WARN}]Não encontrado: {document}[/]")
    builder.build()
    for document in documents:
        model_rag_add(nome, document)
    console.print(f"[{ui.OK}]✓ Especialista '{nome}' criado.[/] Use: hatcli chat --model {nome}")


@model_app.command("use")
def model_use(
    nome: str,
    mensagem: str = typer.Argument("", help="Pergunta"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Aprova comandos sem perguntar"),
) -> None:
    """Pergunta a um especialista (sem pergunta, abre o chat)."""
    _model_or_fail(nome)
    if mensagem:
        _one_shot(mensagem, nome, None, yes)
    else:
        chat(sessao=None, modelo=nome, yes=yes)


@model_app.command("delete")
def model_delete(nome: str) -> None:
    """Apaga um especialista seu."""
    _model_or_fail(nome)
    if not model_registry.delete(nome):
        _fail(f"'{nome}' vem com a hatcli e não pode ser apagado.")
    console.print(f"Modelo '{nome}' apagado.")


@model_app.command("export")
def model_export(nome: str, destino: str) -> None:
    """Exporta para JSON."""
    _model_or_fail(nome).config.save_to_file(Path(destino))
    console.print(f"Exportado para '{destino}'")


@model_app.command("import")
def model_import(origem: str) -> None:
    """Importa de JSON."""
    try:
        config = ModelBuilder.import_from(origem)
    except Exception as exc:
        _fail(f"Falha ao importar: {exc}")
    console.print(f"Modelo '{config.name}' importado.")


@model_app.command("rag-add")
def model_rag_add(nome: str, caminho: str) -> None:
    """Indexa um arquivo (texto ou PDF) ou pasta para o especialista."""
    _model_or_fail(nome)
    rag = get_rag(nome) or LightRAG(name=nome)
    try:
        if Path(caminho).is_dir():
            total = rag.add_directory(caminho)
        else:
            total = rag.add_file(caminho)
    except Exception as exc:
        _fail(str(exc))
    set_rag(nome, rag)
    console.print(f"[{ui.OK}]✓ {total} trecho(s) indexado(s)[/] ({len(rag.chunks)} no total)")



# ------------------------------------------------------------ organização (empresa › área › assunto)
def _org_or_fail(name: str):
    from . import org

    if not org.exists():
        _fail('Ainda não há organização. Crie com: hatcli org init "Nome da empresa"')
    resolved = org.resolve(name)
    layer = org.find(resolved) if resolved else None
    if not layer:
        names = ", ".join(item.name for item in org.layers())
        _fail(f"'{name}' não encontrado. Existem: {names}")
    return layer


def _org_report(name: str, report: dict, total: int) -> None:
    parts = [f"{report[k]} {k}" for k in ("novos", "alterados", "removidos", "ignorados") if report.get(k)]
    console.print(f"  {escape(name)}: " + (", ".join(parts) if parts else "em dia") + f" · {total} trechos")


def _org_draft(layer, overwrite: bool = False) -> None:
    from . import org
    from .provider import LLMMessage

    _require_config()
    engine = Engine(autosave=False)

    def ask(text: str) -> str:
        return engine.provider.chat([LLMMessage("user", text)]).content

    with console.status("Lendo os documentos e redigindo uma proposta…"):
        try:
            proposal = org.draft(layer, ask)
        except (ValueError, ProviderError) as exc:
            _fail(str(exc))
    changed = org.apply_draft(layer, proposal, overwrite=overwrite)
    console.print(f"[{ui.OK}]✓ Rascunho aplicado[/] ({', '.join(changed) or 'nada novo'}). "
                  f"Revise em {escape(str(layer.folder))} antes de usar: é uma proposta, não uma verdade.")


@org_app.command("init")
def org_init(
    nome: str = typer.Argument(..., help="Nome da empresa"),
    descricao: str = typer.Option("", "--descricao", "-d", help="O que a empresa faz"),
    base: str = typer.Option("", "--base", "-b", help="Modelo base de todos os especialistas"),
) -> None:
    """Cria a pasta da organização (a empresa é a camada de cima de todos os especialistas)."""
    from . import org

    try:
        folder = org.init(nome, descricao, base)
    except ValueError as exc:
        _fail(str(exc))
    console.print(f"[{ui.OK}]✓ Organização criada[/] em {escape(str(folder))}\n"
                  f"  Próximo: hatcli org area add financeiro   (áreas prontas: hatcli org templates)")


@org_app.command("templates")
def org_templates_list() -> None:
    """Lista os modelos de área prontos."""
    from .org_templates import AREAS

    _table("Modelos de área", ["Área", "Assuntos sugeridos", "Descrição"],
           [(k, ", ".join(v["topics"]), v["description"]) for k, v in sorted(AREAS.items())])


@org_area_app.command("add")
def org_area_add(
    nome: str,
    descricao: str = typer.Argument("", help="O que a área faz (opcional se usar um modelo)"),
    modelo: str = typer.Option("", "--modelo", "-m", help="Parte de um modelo pronto (hatcli org templates)"),
    docs: list[str] = typer.Option([], "--docs", help="Pasta ou arquivo de documentos da área (repetível)"),
    copiar: bool = typer.Option(False, "--copiar", help="Copia os documentos para a pasta da organização"),
    rascunho: bool = typer.Option(False, "--rascunho", help="O modelo propõe instruções, regras e glossário a partir dos documentos"),
) -> None:
    """Cria uma área. Sem descrição, usa o modelo pronto de mesmo nome (financeiro, juridico, rh, ti…)."""
    from . import org

    try:
        layer = org.add_area(nome, descricao, modelo, docs, copiar)
    except ValueError as exc:
        _fail(str(exc))
    console.print(f"[{ui.OK}]✓ Área criada:[/] {layer.name}   (usar: hatcli chat -e {layer.name})")
    if rascunho:
        _org_draft(layer)


@org_topic_app.command("add")
def org_topic_add(
    area: str,
    nome: str,
    descricao: str = typer.Argument("", help="Sobre o que é o assunto"),
    docs: list[str] = typer.Option([], "--docs", help="Pasta ou arquivo de documentos do assunto (repetível)"),
    copiar: bool = typer.Option(False, "--copiar", help="Copia os documentos para a pasta da organização"),
    rascunho: bool = typer.Option(False, "--rascunho", help="O modelo propõe instruções, regras, glossário e testes a partir dos documentos"),
) -> None:
    """Cria um assunto dentro de uma área e já indexa os documentos."""
    from . import org

    try:
        layer = org.add_topic(area, nome, descricao, docs, copiar)
    except ValueError as exc:
        _fail(str(exc))
    for name, report, total in org.index(layer.name):
        _org_report(name, report, total)
    console.print(f"[{ui.OK}]✓ Assunto criado:[/] {layer.name}   (usar: hatcli chat -e {area}/{layer.title})")
    if rascunho:
        _org_draft(layer)


@org_app.command("list")
def org_list() -> None:
    """Mostra a árvore: empresa › áreas › assuntos."""
    from . import org

    if not org.exists():
        _fail('Ainda não há organização. Crie com: hatcli org init "Nome da empresa"')
    rows = []
    for item in org.layers():
        depth = {"org": 0, "area": 1, "topic": 2}[item.kind]
        rag = org.rag_for(item.name)
        docs = len({c.source for c in rag.chunks}) if rag and item.kind == "org" else \
            len({c.source for _, r in (rag.parts[:1] if rag else []) for c in r.chunks})
        rows.append(("  " * depth + (item.title if item.kind != "org" else f"{item.title} (empresa)"), item.name,
                     docs, str(item.data.get("description") or "")))
    _table(f"Organização · {org.org_dir()}", ["Camada", "Especialista", "Docs próprios", "Descrição"], rows)


@org_app.command("show")
def org_show(nome: str) -> None:
    """Mostra o especialista final (as camadas já juntas) e as pastas que ele consulta."""
    from . import org

    layer = _org_or_fail(nome)
    config = org.compose(layer)
    console.print(Panel(escape(config.system_prompt), title=layer.name, border_style=ui.ACCENT))
    if config.rules:
        console.print("[bold]Regras[/]\n" + "\n".join(f"  {i}. {escape(r)}" for i, r in enumerate(config.rules, 1)))
    console.print(f"[bold]Modelo base:[/] {config.base_model or '(o atual)'}   [bold]Temperatura:[/] {config.temperature}")
    for step in org.chain(layer):
        roots = ", ".join(str(r) for r in step.roots() if r.is_dir()) or "(sem documentos)"
        console.print(f"[bold]{escape(step.title)}[/]: {escape(roots)}")


@org_app.command("index")
def org_index(nome: str = typer.Argument("", help="Camada (vazio = todas)")) -> None:
    """Atualiza o índice de busca: lê só o que é novo ou mudou e esquece o que sumiu."""
    from . import org

    if not org.exists():
        _fail('Ainda não há organização. Crie com: hatcli org init "Nome da empresa"')
    target = _org_or_fail(nome).name if nome else ""
    with console.status("Indexando…"):
        results = org.index(target)
    for name, report, total in results:
        _org_report(name, report, total)


@org_app.command("draft")
def org_draft_command(
    nome: str,
    sobrescrever: bool = typer.Option(False, "--sobrescrever", help="Troca também o que você já escreveu"),
) -> None:
    """O modelo lê os documentos da camada e propõe descrição, instruções, regras, glossário e testes."""
    _org_draft(_org_or_fail(nome), sobrescrever)


@org_app.command("test")
def org_test(
    nome: str,
    recuperacao: bool = typer.Option(False, "--recuperacao", help="Só confere a busca nos documentos (rápido, sem modelo)"),
) -> None:
    """Roda as perguntas de tests.yml e mostra quais o especialista acerta."""
    from . import org

    layer = _org_or_fail(nome)
    if not org.load_tests(layer):
        _fail(f"Sem testes em {layer.folder / 'tests.yml'}. Gere uma proposta com: hatcli org draft {nome}")
    answer = None
    if not recuperacao:
        _require_config()

        def answer(question: str) -> str:
            engine = Engine(permissions=Permissions("plan"), custom_model=layer.name, autosave=False)
            return engine.ask(question)

    results = org.run_tests(layer, answer)
    for r in results:
        mark = f"[{ui.OK}]✓[/]" if r["ok"] else f"[{ui.ERR}]✗[/]"
        extra = "" if r["ok"] else escape(f"  faltou: {r['faltou']}  proibido: {r['proibido']}")
        console.print(f"{mark} {escape(r['pergunta'])}{extra}")
    passed = sum(r["ok"] for r in results)
    console.print(f"\n{passed}/{len(results)} certas" + ("" if recuperacao else " (com o modelo)"))
    if passed < len(results):
        raise typer.Exit(1)


@org_app.command("path")
def org_path() -> None:
    """Mostra onde está a pasta da organização (HATCLI_ORG, .hatcli-org do projeto ou ~/.hatcli/org)."""
    from . import org

    console.print(f"{org.org_dir()}  ({'existe' if org.exists() else 'ainda não criada'})")



# ------------------------------------------------------------ permissões e internet
@app.command("permissoes")
def permissions_command(
    capacidade: str = typer.Argument("", help="terminal | escrita | internet | leitura-externa | skills | predefinicao | reset"),
    valor: str = typer.Argument("", help="on | ask | off (ou o nome da predefinição)"),
) -> None:
    """Mostra e muda o que a hatcli pode fazer nesta máquina (rodar comandos, gravar, internet…)."""
    from . import policy

    try:
        if not capacidade or capacidade == "status":
            pass
        elif capacidade in ("predefinicao", "predefinição", "preset"):
            if not valor:
                for k, v in policy.PRESET_HELP.items():
                    console.print(f"  [bold]{k}[/]: {escape(v)}")
                return
            policy.apply_preset(valor)
        elif capacidade == "reset":
            policy.reset()
        else:
            if note := policy.set_state(capacidade, valor):
                console.print(f"[{ui.WARN}]! {escape(note)}[/]")
    except ValueError as exc:
        _fail(str(exc))
    console.print(Markdown(policy.table()))
    console.print(f"\n[{ui.MUTED}]Seu arquivo: {policy.user_file()}   ·   Do administrador: "
                  f"{', '.join(str(f) for f in policy.admin_files())}[/]")


@web_app.command("status")
def web_status() -> None:
    """Mostra se a internet está liberada e qual buscador está configurado."""
    from . import web

    console.print(Markdown(web.status()))


@web_app.command("setup")
def web_setup() -> None:
    """Configura o buscador (SearXNG próprio, Brave ou Tavily). Ler páginas não precisa de configuração."""
    from . import web

    console.print("Ler páginas (web_fetch) já funciona sem configurar. Para PESQUISAR é preciso um buscador:\n"
                  "  1. SearXNG que a empresa já tem (informe o endereço)\n  2. Brave Search (chave de API, tem plano grátis)\n"
                  "  3. Tavily (chave de API)\n  Para instalar um SearXNG próprio agora: hatcli web searxng")
    choice = Prompt.ask("Qual usar?", choices=["1", "2", "3"], default="2")
    values: dict[str, str] = {}
    if choice == "1":
        values["HATCLI_SEARCH_URL"] = Prompt.ask("Endereço do SearXNG (ex.: https://busca.suaempresa.com)").strip()
    elif choice == "2":
        values["BRAVE_API_KEY"] = Prompt.ask("BRAVE_API_KEY", password=True).strip()
    else:
        values["TAVILY_API_KEY"] = Prompt.ask("TAVILY_API_KEY", password=True).strip()
    if not any(values.values()):
        _fail("Nada informado.")
    save_user_env(values)
    for key, value in values.items():
        os.environ[key] = value
    console.print(f"[{ui.OK}]✓ Gravado em ~/.hatcli/.env[/]")
    console.print(Markdown(web.status()))


@web_app.command("searxng")
def web_searxng(
    pasta: str = typer.Option("", "--pasta", help="Onde instalar (padrão: ~/.hatcli/searxng)"),
    porta: int = typer.Option(8888, "--porta", help="Porta local (só 127.0.0.1)"),
    sim: bool = typer.Option(False, "--sim", "-y", help="Não pede confirmação"),
) -> None:
    """Instala um SearXNG próprio (buscador privado, sem custo) e liga à hatcli. Sem Docker nem root."""
    import shutil
    import subprocess

    script = paths.BUNDLED_SCRIPTS / "install-searxng.sh"
    if not script.is_file() or not shutil.which("bash") or not shutil.which("git"):
        _fail("Precisa de bash e git, e do script que vem com a hatcli. Veja o README (Internet e permissões).")
    target = pasta or str(paths.home() / "searxng")
    console.print(f"Vai baixar o SearXNG oficial (github.com/searxng/searxng), criar um ambiente em {escape(target)}, "
                  f"abrir um serviço só em 127.0.0.1:{porta} e, se houver systemd de usuário, deixá-lo ligado no boot.")
    if not sim and not Confirm.ask("Instalar agora?", default=True):
        raise typer.Exit(0)
    done = subprocess.run(["bash", str(script), target, str(porta)])
    if done.returncode != 0:
        _fail("A instalação falhou; veja as mensagens acima.")
    save_user_env({"HATCLI_SEARCH_URL": f"http://127.0.0.1:{porta}"})
    os.environ["HATCLI_SEARCH_URL"] = f"http://127.0.0.1:{porta}"
    console.print(f"[{ui.OK}]✓ Ligado à hatcli[/] (HATCLI_SEARCH_URL em ~/.hatcli/.env)")
    from . import web

    console.print(Markdown(web.status()))


@web_app.command("fetch")
def web_fetch_command(url: str, inicio: int = typer.Option(0, "--inicio", help="Posição para continuar uma página longa")) -> None:
    """Testa a leitura de uma página (a mesma ferramenta que o modelo usa)."""
    from . import policy, web

    if not web.enabled():
        _fail("A internet está desligada (veja /permissoes).")
    try:
        console.print(escape(web.fetch(url, inicio)))
    except web.WebError as exc:
        _fail(str(exc))


# ------------------------------------------------------------ configuração
@app.command()
def setup() -> None:
    """Assistente de configuração (grava em ~/.hatcli/.env)."""
    console.print(Panel.fit("[bold]Configuração da hatcli[/]", border_style=ui.ACCENT))
    notes = {
        "hatkg": "servidor da HAT (api.hatkg.com, portal ai.hatkg.com)",
        "ollama": "Ollama local ou outro servidor",
        "openai": "API da OpenAI", "anthropic": "API da Anthropic (Claude)", "grok": "API da xAI (Grok)",
        "claude-cli": "assinatura Claude, via o CLI 'claude'", "codex-cli": "assinatura ChatGPT, via o CLI 'codex'",
    }
    for name in PROVIDERS:
        console.print(f"  [{ui.ACCENT}]{name:<11}[/] {notes[name]}")
    current = CONFIG.provider if CONFIG.provider in PROVIDERS else "hatkg"
    provider = Prompt.ask("Provedor", choices=list(PROVIDERS), default=current)
    values = {"DEFAULT_PROVIDER": provider}
    keys = {"hatkg": ("HATCLI_API_KEY", CONFIG.hatcli_api_key), "ollama": ("HATCLI_API_KEY", CONFIG.hatcli_api_key),
            "openai": ("OPENAI_API_KEY", CONFIG.openai_api_key),
            "anthropic": ("ANTHROPIC_API_KEY", CONFIG.anthropic_api_key),
            "grok": ("XAI_API_KEY", CONFIG.xai_api_key)}
    if provider in HATKG_ALIASES:
        default_url = CONFIG.ollama_base_url or DEFAULT_OLLAMA_URL
        values["OLLAMA_BASE_URL"] = default_url if provider == "hatkg" else Prompt.ask("Endereço do servidor", default=default_url)
    if provider.endswith("-cli"):
        binary = provider.split("-")[0]
        if not shutil.which(binary):
            console.print(f"[{ui.WARN}]! O CLI '{binary}' não está instalado ou não está no PATH. "
                          f"Instale e entre com a sua conta; depois rode 'hatcli doctor'.[/]")
    else:
        key_name, existing = keys[provider]
        hint = " (enter mantém a atual)" if existing else ""
        values[key_name] = Prompt.ask(f"Chave de API{hint}", password=True, default="", show_default=False) or existing or ""

    save_user_env(values)
    reload_config()
    default = CONFIG.model if current == provider else DEFAULT_MODELS[provider]
    try:
        models = get_provider(CONFIG).list_models()
        console.print(f"[{ui.OK}]✓ Conectado.[/] Modelos: {escape(', '.join(models[:12]))}")
        if models and default not in models:
            default = models[0]
    except ProviderError as exc:
        console.print(f"[{ui.WARN}]! {escape(str(exc))}[/]")
    model = Prompt.ask("Modelo padrão", default=default)
    values = {"DEFAULT_MODEL": model}
    if provider in HATKG_ALIASES:
        values["OLLAMA_MODEL"] = model
    file = save_user_env(values)
    reload_config()
    console.print(f"[{ui.OK}]✓ Salvo em {file}[/] (permissão só para você). "
                  "Troque de provedor a qualquer momento com /provider.")


app.command("config-setup", hidden=True)(setup)


@app.command()
def config() -> None:
    """Mostra a configuração (sem expor segredos)."""
    yes_no = lambda v: "configurada" if v else "não"
    _table("Configuração", ["Chave", "Valor"], [
        ("provider", CONFIG.provider), ("model", CONFIG.model),
        ("ollama_base_url", CONFIG.ollama_base_url), ("max_tokens", CONFIG.max_tokens),
        ("temperature", CONFIG.temperature), ("num_ctx", CONFIG.num_ctx),
        ("hatcli_api_key", yes_no(CONFIG.hatcli_api_key)), ("xai_api_key", yes_no(CONFIG.xai_api_key)),
        ("openai_api_key", yes_no(CONFIG.openai_api_key)),
        ("anthropic_api_key", yes_no(CONFIG.anthropic_api_key)),
        ("pasta de dados", paths.home()),
    ])


@app.command()
def models() -> None:
    """Lista os modelos disponíveis no provedor."""
    _require_config()
    try:
        names = get_provider(CONFIG).list_models()
    except ProviderError as exc:
        _fail(str(exc))
    for name in names:
        console.print(("● " if name == CONFIG.model else "  ") + escape(name))


@app.command()
def doctor() -> None:
    """Verifica instalação e conexão."""
    failures = 0

    def check(ok: bool, message: str, warn: bool = False) -> None:
        nonlocal failures
        mark, color = ("✓", ui.OK) if ok else ("!", ui.WARN) if warn else ("✗", ui.ERR)
        failures += not ok and not warn
        console.print(f"  [{color}]{mark}[/] {escape(message)}")

    console.print(f"[bold]hatcli doctor[/] v{__version__}")
    check(True, f"Python {sys.version.split()[0]} em {sys.executable}")
    problems = CONFIG.validate()
    check(not problems, "; ".join(problems) or f"Configuração: {CONFIG.provider} / {CONFIG.model}")
    if not problems:
        try:
            names = get_provider(CONFIG).list_models()
            check(True, f"Conexão com o provedor ({len(names)} modelos)")
            check(CONFIG.model in names, f"Modelo '{CONFIG.model}' disponível", warn=True)
        except ProviderError as exc:
            check(False, str(exc))
    check(True, f"{len(skill_registry.list())} skills, {len(agent_registry.list())} agentes, "
                f"{len(model_registry.list())} especialistas")
    import shutil

    check(bool(shutil.which("git")), "git disponível", warn=True)
    check(graph.available(), "graft (mapa do código) instalado" if graph.available()
          else "graft não instalado: rode 'hatcli graph install' (opcional)", warn=True)
    for binary, what in (("claude", "assinatura Claude"), ("codex", "assinatura ChatGPT")):
        check(bool(shutil.which(binary)), f"CLI '{binary}' ({what})" if shutil.which(binary)
              else f"CLI '{binary}' ausente (só necessário para {what})", warn=True)
    check(not plugins.untrusted_plugins(), "Plugins do projeto carregados (ou inexistentes)", warn=True)
    if failures:
        _fail(f"{failures} problema(s) encontrado(s).")
    console.print(f"[bold {ui.OK}]Tudo pronto.[/]")


@app.command()
def trust() -> None:
    """Confia na pasta atual: carrega o .env e os plugins dela."""
    folder = Path.cwd()
    console.print(f"Plugins de [bold]{escape(str(folder))}[/] são código Python que rodará no seu computador.")
    if not Confirm.ask("Confiar nesta pasta?", default=False):
        raise typer.Exit(1)
    paths.trust(folder)
    console.print(f"[{ui.OK}]✓ Pasta confiável.[/]")


@app.command()
def init(nome: str = typer.Argument("meu-projeto", help="Nome do projeto")) -> None:
    """Cria um projeto Python inicial."""
    target = Path(nome)
    if target.exists():
        _fail(f"'{nome}' já existe.")
    title = target.name
    files = {
        ".gitignore": ".venv/\n.env\n__pycache__/\n*.pyc\n*.egg-info/\n.pytest_cache/\n",
        "README.md": f"# {title}\n\nProjeto gerado pela hatcli.\n\n## Testes\n\n```bash\npytest\n```\n",
        "pyproject.toml": '[tool.pytest.ini_options]\npythonpath = ["."]\n',
        "src/__init__.py": "",
        "src/main.py": f'def hello():\n    return "Olá, {title}!"\n\n\nif __name__ == "__main__":\n    print(hello())\n',
        "tests/test_main.py": 'from src.main import hello\n\n\ndef test_hello():\n    assert hello().startswith("Olá")\n',
    }
    for relative, content in files.items():
        file = target / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")
    console.print(f"[{ui.OK}]✓ Projeto '{escape(nome)}' criado.[/]  cd {escape(nome)} && hatcli")


@app.command()
def version() -> None:
    """Mostra a versão."""
    console.print(f"hatcli v{__version__}")


def main() -> None:
    try:
        app(prog_name="hatcli")
    except KeyboardInterrupt:
        sys.exit(130)


if __name__ == "__main__":
    main()
