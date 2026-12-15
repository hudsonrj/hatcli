"""Comandos "/" compartilhados entre a TUI e o chat no terminal."""

from __future__ import annotations

import os

import shlex
from dataclasses import dataclass
from typing import Callable, Optional

from . import agent_skills, context_manager, graph, routines
from .agents import agent_registry
from .agents import custom as custom_agents
from .engine import Engine
from .models.registry import model_registry
from .config import PROVIDERS
from .session import clean_name, delete_session, find_session, latest_session, list_sessions, session_info, session_title
from .skills import skill_registry

MODES = {"plan": "plan", "plano": "plan", "ask": "ask", "perguntar": "ask", "edits": "edits",
         "editar": "edits", "auto": "auto", "automatico": "auto", "automático": "auto"}
MODE_INFO = {
    "plan": "só lê e propõe um plano; nada é alterado",
    "ask": "pergunta antes de editar ou rodar comandos",
    "edits": "edita arquivos sozinho; comandos ainda perguntam",
    "auto": "executa tudo sozinho (a lista de bloqueio continua valendo)",
}

COMMANDS = {
    "/help": "mostra a ajuda",
    "/copy": "copia a última resposta (/copy all: a conversa toda; atalho ctrl+y)",
    "/permissoes": "o que a hatcli pode fazer: terminal, escrita, internet… (on | ask | off, ou uma predefinição)",
    "/web": "acesso à internet: on | off | status",
    "/perfil": "perfil de uso: gestor | analista | projetos | area | dev (muda o jeito de responder)",
    "/receitas": "modelos de trabalho prontos (ata, status, riscos, resumo executivo…)",
    "/especialista": "escolha automática de agente especialista e de área da empresa: on | off | status",
    "/mode": "modo de execução: plan | ask | edits | auto",
    "/plan": "liga/desliga o modo plano (só lê e propõe)",
    "/auto": "liga/desliga a execução automática",
    "/new": "começa uma conversa nova",
    "/resume": "retoma uma conversa (lista com busca; ou /resume <trecho do título | last>)",
    "/compact": "comprime o contexto: /compact [foco]",
    "/context": "mostra quanto da janela de contexto está em uso",
    "/undo": "desfaz o último pedido (arquivos e conversa)",
    "/todo": "mostra o plano de tarefas atual",
    "/memory": "memória do projeto: /memory [anotação]",
    "/provider": "troca de provedor: hatkg, claude-cli, codex-cli, openai, anthropic, grok",
    "/model": "troca o modelo do provedor",
    "/expert": "ativa um especialista (modelo customizado)",
    "/agent": "executa um agente: /agent <nome> <pedido> · /agent new <nome> <descrição>",
    "/skill": "executa uma skill: /skill <nome> [argumentos]",
    "/import": "importa skills (pasta ou URL git/GitHub): /import <origem>",
    "/routine": "rotinas: list | run | new | show | schedule | unschedule",
    "/parallel": "investiga em paralelo: /parallel tarefa 1 | tarefa 2",
    "/graph": "mapa do código (graft): build | status | install",
    "/session": "novo | usar | salvar | deletar <nome>",
    "/list": "agents | skills | sessions | experts | routines",
    "/quit": "sai",
}

HELP = """**Comandos**

""" + "\n".join(f"- `{k}` — {v}" for k, v in COMMANDS.items()) + """

**Dicas**

- `shift+tab` troca o modo (plano → perguntar → editar → automático)
- `@caminho/arquivo` anexa um arquivo à mensagem
- o contexto é compactado sozinho perto do limite; `/compact` faz isso na hora
"""


@dataclass
class Outcome:
    kind: str  # "text" | "ask" | "agent" | "pick" | "reset" | "quit" | "error" | "work"
    text: str = ""
    arg: str = ""
    instructions: str = ""
    work: Optional[Callable[[object], str]] = None  # tarefa demorada: roda fora da interface


def _listing(what: str) -> str:
    if what == "agents":
        rows = [f"- **{a.name}** — {a.description}" for a in agent_registry.list()]
    elif what == "skills":
        rows = [f"- **{s.name}** — {s.description}" for s in skill_registry.list()]
        rows += [f"- **{s.name}** ({s.origin}) — {s.description[:100]}" for s in agent_skills.discover().values()]
    elif what == "routines":
        rows = [f"- **{r.name}** [{r.mode}] — {r.description}" for r in routines.discover().values()]
    elif what == "experts":
        rows = [f"- **{m.name}** — {m.description}" for m in model_registry.list()]
    elif what == "sessions":
        rows = [f"- **{n}** — {session_title(n)}" for n in list_sessions()]
    else:
        return "Use: `/list agents|skills|sessions|experts|routines`"
    return "\n".join(rows) or "Nada por aqui ainda."


def handle(engine: Engine, line: str) -> Outcome:
    command, _, rest = line.strip().partition(" ")
    rest = rest.strip()
    try:
        if command in ("/quit", "/exit", "/sair"):
            return Outcome("quit")
        if command in ("/help", "/ajuda"):
            return Outcome("text", HELP)
        if command in ("/new", "/clear"):
            engine.new_session()
            return Outcome("reset", "Conversa nova.")
        if command in ("/yolo", "/auto"):
            return _set_mode(engine, "ask" if engine.permissions.mode == "auto" else "auto")
        if command == "/plan":
            return _set_mode(engine, "ask" if engine.permissions.mode == "plan" else "plan")
        if command == "/mode":
            if not rest:
                return Outcome("pick", arg="mode")
            if rest not in MODES:
                return Outcome("error", "Use: /mode plan | ask | edits | auto")
            return _set_mode(engine, MODES[rest])
        if command == "/compact":
            return Outcome("work", work=lambda ev: engine.compact(rest))
        if command == "/context":
            return Outcome("text", _context(engine))
        if command == "/undo":
            return Outcome("text", engine.undo())
        if command == "/todo":
            return Outcome("text", _todo(engine))
        if command == "/memory":
            return Outcome("text", context_manager.remember(rest) if rest else
                           (context_manager.read_memory() or "Nenhuma anotação ainda. Use `/memory <anotação>`."))
        if command in ("/permissoes", "/permissões", "/permissions"):
            return Outcome("text", _permissions(engine, rest))
        if command == "/web":
            return Outcome("text", _web(engine, rest))
        if command in ("/perfil", "/profile"):
            return Outcome("text", _profile(engine, rest))
        if command in ("/receitas", "/recipes"):
            return Outcome("text", agent_skills.recipes_text(engine.profile))
        if command in ("/especialista", "/specialist"):
            return Outcome("text", _specialist(engine, rest.lower()))
        if command == "/resume":
            if not rest:
                return Outcome("pick", arg="session")
            name = find_session(rest)
            if not name:
                return Outcome("error", f"Nenhuma conversa corresponde a `{rest}`. Use /resume para escolher.")
            engine.load(name)
            info = session_info(name)
            note = f"Conversa retomada: {info['title'][:50]} ({info['turns']} pedido(s), {info['ago']})."
            if info["cwd"] and info["cwd"] != os.getcwd():
                note += f" Atenção: foi feita em {info['cwd']}."
            return Outcome("reset", note)
        if command == "/provider":
            if not rest:
                return Outcome("pick", arg="provider")
            model = engine.set_provider(rest)
            return Outcome("text", f"Provedor `{rest}` · modelo `{model}`." + (
                "\n\nNeste modo a conversa usa o CLI oficial, **sem** as ferramentas da hatcli."
                if rest.endswith("-cli") else ""))
        if command == "/import":
            if not rest:
                return Outcome("error", "Use: /import <pasta ou URL git/GitHub> [--force]")
            force = "--force" in rest.split()
            source = " ".join(w for w in rest.split() if w != "--force")
            return Outcome("work", work=lambda ev: _import(source, force))
        if command == "/graph":
            return _graph(rest)
        if command == "/parallel":
            tasks = [s.strip() for s in rest.split("|") if s.strip()]
            if len(tasks) < 2:
                return Outcome("error", "Use: /parallel tarefa 1 | tarefa 2 | ...")
            return Outcome("work", work=lambda ev: engine.run_parallel(tasks, ev))
        if command == "/routine":
            return _routine(engine, rest)
        if command == "/sessions" and not rest:
            return Outcome("pick", arg="session")
        if command == "/list":
            return Outcome("text", _listing(rest))
        if command == "/session":
            action, _, name = rest.partition(" ")
            if action == "list":
                return Outcome("text", _listing("sessions"))
            if action == "salvar":
                engine.save()
                return Outcome("text", f"Sessão `{engine.session_name}` salva.")
            if action in ("novo", "usar", "deletar") and name:
                name = clean_name(name)
                if action == "deletar":
                    found = delete_session(name)
                    if name == engine.session_name:
                        engine.new_session()
                    return Outcome("text", f"Sessão `{name}` {'apagada' if found else 'não encontrada'}.")
                if action == "novo":
                    engine.new_session()
                    engine.session_name = name
                    return Outcome("reset", f"Nova sessão `{name}`.")
                engine.load(name)
                return Outcome("reset", f"Sessão `{name}` carregada.")
            return Outcome("error", "Use: /session list | novo <nome> | usar <nome> | salvar | deletar <nome>")
        if command == "/model":
            if not rest:
                return Outcome("pick", arg="model")
            engine.set_model(rest)
            return Outcome("text", f"Modelo: `{rest}`")
        if command == "/expert":
            if not rest:
                return Outcome("pick", arg="expert")
            engine.use_custom_model(None if rest == "off" else rest)
            return Outcome("text", "Especialista desativado." if rest == "off"
                           else f"Especialista `{rest}` ativo ({engine.model}).")
        if command == "/agent":
            name, _, message = rest.partition(" ")
            if name in ("new", "novo"):
                new_name, _, description = message.partition(" ")
                if not new_name or not description.strip():
                    return Outcome("error", "Use: /agent new <nome> <o que o agente faz>")
                return Outcome("work", work=lambda ev: _new_agent(engine, new_name, description.strip()))
            if not agent_registry.get(name) or not message.strip():
                return Outcome("error", "Use: /agent <nome> <pedido>\n" + _listing("agents"))
            return Outcome("agent", message.strip(), arg=name)
        if command == "/skill" or skill_registry.get(command[1:]):
            name, _, args = rest.partition(" ") if command == "/skill" else (command[1:], "", rest)
            skill = skill_registry.get(name)
            if not skill:
                return Outcome("error", f"Skill não encontrada: {name or '(vazio)'}. Veja /list skills.")
            result = skill.run(args)
            if not result.ok:
                return Outcome("error", result.error or "erro desconhecido")
            if skill.prompt and args:
                return Outcome("ask", args, instructions=f"Siga este roteiro:\n{result.output}")
            return Outcome("text", f"```text\n{result.output}\n```")
    except ValueError as exc:
        return Outcome("error", str(exc))
    return Outcome("error", f"Comando desconhecido: {command}. Use /help.")


def _set_mode(engine: Engine, mode: str) -> Outcome:
    engine.permissions.mode = mode
    extra = "\n\n⚠ Tudo roda sem perguntar. Comandos destrutivos óbvios continuam bloqueados." if mode == "auto" else ""
    return Outcome("text", f"Modo **{mode}**: {MODE_INFO[mode]}.{extra}")


def _context(engine: Engine) -> str:
    used, limit = engine.context_usage()
    percent = min(100, used * 100 // max(limit, 1))
    bar = "█" * (percent // 5) + "░" * (20 - percent // 5)
    spent = engine.usage["input"] + engine.usage["output"]
    text = (f"`{bar}` **{percent}%** · ~{used:,} de {limit:,} tokens\n\n"
            f"{len(engine.messages)} mensagens. `/compact` comprime; perto de "
            f"{int(context_manager.COMPACT_AT * 100)}% isso acontece sozinho.\n\n"
            f"Gastos nesta conversa: **{spent:,}** tokens (entrada {engine.usage['input']:,}, "
            f"saída {engine.usage['output']:,}).")
    avoided, share = engine.graph_report()
    if avoided:
        text += (f"\n\nMapa do código (graft): **~{avoided:,} tokens evitados** (~{share}% do que seria enviado), "
                 f"em {engine.graph_calls} consulta(s). Estimativa: conta o arquivo inteiro que o `code_outline` "
                 f"poupou de ler, reenviado a cada requisição.")
    return text.replace(",", ".")


def _refresh(engine: Engine) -> None:
    if engine.messages:
        engine.messages[0] = engine._system()  # o prompt lista o que está bloqueado


def _permissions(engine: Engine, arg: str) -> str:
    from . import policy

    words = arg.split()
    try:
        if not words or words[0] == "status":
            return policy.table()
        if words[0] in ("predefinicao", "predefinição", "preset", "perfil"):
            if len(words) < 2:
                return "Predefinições:\n" + "\n".join(f"- `{k}`: {v}" for k, v in policy.PRESET_HELP.items())
            policy.apply_preset(words[1].lower())
            _refresh(engine)
            return f"Predefinição **{words[1]}** aplicada.\n\n{policy.table()}"
        if words[0] in ("reset", "padrao", "padrão", "limpar"):
            policy.reset()
            _refresh(engine)
            return f"Suas escolhas foram apagadas (travas do administrador continuam).\n\n{policy.table()}"
        if len(words) == 2:
            warning = policy.set_state(words[0], words[1])
            _refresh(engine)
            return (warning + "\n\n" if warning else "") + policy.table()
    except ValueError as exc:
        return str(exc)
    return "Use: `/permissoes`, `/permissoes <capacidade> on|ask|off`, `/permissoes predefinicao <nome>` ou `/permissoes reset`."


def _web(engine: Engine, arg: str) -> str:
    from . import policy, web

    arg = arg.strip().lower()
    if arg in ("on", "ligar", "liga"):
        note = policy.set_state("internet", "on")
        _refresh(engine)
        return (note + "\n\n" if note else "") + web.status()
    if arg in ("off", "desligar", "desliga"):
        policy.set_state("internet", "off")
        _refresh(engine)
        return web.status()
    return web.status()


def _profile(engine: Engine, arg: str) -> str:
    from . import profiles
    from .config import save_user_env

    arg = arg.strip().lower()
    if not arg or arg == "status":
        current = profiles.PROFILES[engine.profile]
        return (f"Perfil atual: **{current.key}** — {current.title}.\n\n{profiles.table()}\n\n"
                "Troque com `/perfil <nome>`; a escolha fica gravada para as próximas conversas.")
    try:
        profile = engine.use_profile(arg)
    except ValueError as exc:
        return str(exc)
    save_user_env({"HATCLI_PROFILE": profile.key})
    note = "" if profile.shell else " Neste perfil o modelo não usa o terminal."
    return f"Perfil: **{profile.key}** — {profile.title}.{note} Veja as receitas com `/receitas`."


def _specialist(engine: Engine, arg: str) -> str:
    from .config import save_user_env

    if arg in ("on", "ligar", "liga", "1"):
        engine.auto_agent = True
        save_user_env({"HATCLI_AUTO_AGENT": "1"})
        return ("Escolha automática de especialista **ligada**: a cada pedido a hatcli usa o agente que combina "
                "(só quando tem confiança). Desligue com `/especialista off`.")
    if arg in ("off", "desligar", "desliga", "0"):
        engine.auto_agent = False
        save_user_env({"HATCLI_AUTO_AGENT": "0"})
        return "Escolha automática de especialista **desligada**. Você ainda pode chamar um à mão: `/agent <nome> <pedido>`."
    if arg not in ("", "status"):
        return "Use: `/especialista on | off | status`"
    state = "ligada" if engine.auto_agent else "desligada"
    last = f" Último escolhido: **{engine.active_specialist}**." if engine.active_specialist else ""
    return (f"Escolha automática de especialista: **{state}**.{last}\n\n"
            "`/especialista on|off` muda e grava a preferência (`HATCLI_AUTO_AGENT`).")


def _todo(engine: Engine) -> str:
    if not engine.todos:
        return "Nenhum plano ainda. Em tarefas longas o modelo cria uma lista de passos."
    icon = {"feito": "☑", "fazendo": "◐", "a fazer": "☐"}
    return "\n".join(f"- {icon.get(t['status'], '☐')} {t['text']}" for t in engine.todos)


def _import(source: str, force: bool) -> str:
    try:
        done, skipped = agent_skills.install(source, force)
    except (ValueError, OSError) as exc:
        return f"ERRO: {exc}"
    lines = [f"Importadas: {', '.join(f'`{n}`' for n in done)}" if done else "Nenhuma skill importada."]
    lines += [f"- ignorada — {s}" for s in skipped]
    if done:
        lines.append("\nSão instruções em texto (e scripts opcionais): revise antes de rodar qualquer script delas.")
    return "\n".join(lines)


def _graph(arg: str) -> Outcome:
    action = arg.split()[0] if arg else "status"
    if action == "install":
        return Outcome("work", work=lambda ev: graph.install())
    if action == "build":
        return Outcome("work", work=lambda ev: graph.build())
    if not graph.available():
        return Outcome("text", "O graft não está instalado. Rode `/graph install` (precisa de Node 20+).")
    ready = (graph.cache_dir() / "INDEX.md").exists()
    return Outcome("text", "graft ativo. " + ("Mapa deste projeto pronto." if ready
                                              else "Rode `/graph build` para mapear este projeto."))


def _new_agent(engine: Engine, name: str, description: str) -> str:
    prompt = draft_agent_prompt(engine, name, description)
    file = custom_agents.create(name, description, prompt)
    return f"Agente `{name}` criado em `{file}`. Use: `/agent {name} <pedido>` (edite o arquivo para ajustar).\n\n{prompt}"


def draft_agent_prompt(engine: Engine, name: str, description: str) -> str:
    """Pede ao modelo um system prompt; se falhar, usa um modelo-base."""
    from .provider import LLMMessage, ProviderError

    request = (f"Escreva o system prompt (em português do Brasil, até 15 linhas) de um agente chamado "
               f"'{name}' cuja função é: {description}. Defina papel, método de trabalho, formato da "
               f"resposta e limites. Responda só com o prompt.")
    try:
        text = engine.provider.chat([LLMMessage("user", request)]).content.strip()
    except ProviderError:
        text = ""
    return text or (f"Você é um especialista em: {description}. Seja direto, verifique antes de afirmar, "
                    f"cite arquivos e linhas, e diga quando não tiver certeza. Responda em português do Brasil.")


def _routine(engine: Engine, rest: str) -> Outcome:
    action, _, tail = rest.partition(" ")
    tail = tail.strip()
    try:
        if action in ("", "list"):
            return Outcome("text", _listing("routines"))
        if action == "show":
            routine = routines.get(tail)
            body = "\n\n---\n\n".join(routine.steps)
            return Outcome("text", f"**{routine.name}** · modo `{routine.mode}`\n\n{body}")
        if action == "run":
            name, _, args = tail.partition(" ")
            routines.get(name)
            return Outcome("work", work=lambda ev: routines.run(engine, name, args, ev))
        if action in ("new", "novo"):
            name, _, prompt = tail.partition(" ")
            if not name or not prompt.strip():
                return Outcome("error", "Use: /routine new <nome> <pedido>  (modo plano por padrão)")
            file = routines.create(name, prompt)
            return Outcome("text", f"Rotina `{name}` criada em `{file}`. Rode com `/routine run {name}`.")
        if action == "schedule":
            parts = shlex.split(tail)
            if len(parts) != 2:
                return Outcome("error", 'Use: /routine schedule <nome> "<cron>"  ex.: "0 8 * * 1-5"')
            log = routines.schedule(parts[0], parts[1])
            return Outcome("text", f"Agendada. Saída em `{log}`. Roda nesta pasta, no modo da rotina "
                                   f"(`{routines.get(parts[0]).mode}`).")
        if action == "unschedule":
            return Outcome("text", "Agendamento removido." if routines.unschedule(tail) else "Não estava agendada.")
    except ValueError as exc:
        return Outcome("error", str(exc))
    return Outcome("error", "Use: /routine list | show | run | new | schedule | unschedule")
