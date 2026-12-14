import os
import stat
from pathlib import Path

import pytest
from conftest import Fake, tool_call

from hatcli import agent_skills, commands, context_manager, graph, routines
from hatcli.agents import agent_registry
from hatcli.agents import custom as custom_agents
from hatcli.config import CONFIG
from hatcli.engine import Engine, Events
from hatcli.provider import LLMMessage, LLMResponse, ProviderError, get_provider
from hatcli.security import Permissions


def script(folder: Path, name: str, body: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / name
    file.write_text("#!/bin/sh\n" + body)
    file.chmod(file.stat().st_mode | stat.S_IEXEC)
    return file


def make_skill(root: Path, name="revisar-sql", description="Revisa SQL") -> Path:
    folder = root / name
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {description}\n---\nPasso 1: leia.\n")
    (folder / "references").mkdir()
    (folder / "references" / "guia.md").write_text("guia detalhado")
    return folder


# ------------------------------------------------------------ modos
def test_plan_mode_blocks_changes_and_hides_tools():
    fake = Fake(tool_call("write_file", path="x.txt", content="oi"), "ok")
    engine = Engine(provider=fake, permissions=Permissions("plan"))
    assert "write_file" not in [d["name"] for d in engine.tool_defs()]
    engine.ask("crie")
    assert not Path("x.txt").exists()
    assert "indisponível" in fake.calls[1][0][-1].content
    assert "MODO PLANO" in fake.calls[0][0][-1].content or any("MODO PLANO" in m.content for m in fake.calls[0][0])


@pytest.mark.parametrize("requested,current,expected", [
    ("auto", "ask", "ask"), ("plan", "auto", "plan"), ("edits", "auto", "edits"), ("", "ask", "ask"),
    ("auto", "plan", "plan"),
])
def test_restrict_never_widens(requested, current, expected):
    assert Permissions(current).restrict(requested) == expected


def test_edits_mode_writes_files_but_asks_for_shell():
    asked = []
    fake = Fake(tool_call("write_file", path="a.txt", content="1"), "feito")
    engine = Engine(provider=fake, permissions=Permissions("edits", lambda n, s: asked.append(n) or "no"))
    engine.ask("crie")
    assert Path("a.txt").read_text() == "1" and asked == []
    fake2 = Fake(tool_call("run_shell", command="touch b"), "feito")
    Engine(provider=fake2, permissions=Permissions("edits", lambda n, s: asked.append(n) or "no")).ask("rode")
    assert asked == ["run_shell"] and not Path("b").exists()


def test_undo_restores_files_and_messages():
    Path("a.txt").write_text("antes")
    fake = Fake(tool_call("write_file", path="a.txt", content="depois"), "feito")
    engine = Engine(provider=fake, permissions=Permissions("auto"), autosave=False)
    engine.ask("troque")
    assert Path("a.txt").read_text() == "depois"
    assert "restaurados" in engine.undo()
    assert Path("a.txt").read_text() == "antes" and len(engine.messages) == 1
    assert engine.undo() == "Nada para desfazer."


def test_update_plan_tool_and_commands():
    fake = Fake(tool_call("update_plan", items=["[x] ler", "[~] editar", "[ ] testar"]), "pronto")
    seen = []

    class Ev(Events):
        def plan(self, items):
            seen.append(items)

    engine = Engine(provider=fake, permissions=Permissions("auto"), autosave=False)
    engine.ask("planeje", Ev())
    assert [t["status"] for t in seen[0]] == ["feito", "fazendo", "a fazer"]
    assert "editar" in commands.handle(engine, "/todo").text
    assert "plan" in commands.handle(engine, "/plan").text and engine.permissions.mode == "plan"
    assert commands.handle(engine, "/plan").kind == "text" and engine.permissions.mode == "ask"
    assert commands.handle(engine, "/mode xyz").kind == "error"
    assert "%" in commands.handle(engine, "/context").text


def test_parallel_reads_and_spawn_agents():
    Path("a.txt").write_text("A")
    Path("b.txt").write_text("B")
    calls = LLMResponse("", [
        {"id": "1", "name": "read_file", "arguments": {"path": "a.txt"}},
        {"id": "2", "name": "read_file", "arguments": {"path": "b.txt"}},
    ])
    fake = Fake(calls, "li os dois")
    engine = Engine(provider=fake, permissions=Permissions("ask"), autosave=False)
    engine.ask("leia")
    outputs = [m.content for m in engine.messages if m.role == "tool"]
    assert "A" in outputs[0] and "B" in outputs[1]

    spawn = Fake(tool_call("spawn_agents", tasks=["investigue A", "investigue B"]), "síntese")
    engine = Engine(provider=spawn, permissions=Permissions("ask"), autosave=False,
                    provider_factory=lambda: Fake("resumo sub"))
    assert engine.ask("paralelo") == "síntese"
    result = [m.content for m in engine.messages if m.role == "tool"][0]
    assert result.count("Subagente") == 2 and "resumo sub" in result


# ------------------------------------------------------------ contexto
def test_trim_tool_results_keeps_recent():
    msgs = [LLMMessage("system", "s")]
    for i in range(7):
        msgs.append(LLMMessage("tool", f"{i}" * 2000, tool_call_id=str(i), name="read_file"))
    out = context_manager.trim_tool_results(msgs, keep=4)
    assert "removido" in out[1].content and out[-1].content == msgs[-1].content
    assert len(msgs[1].content) == 2000  # a original não muda


def test_compact_summarizes_keeps_plan_and_recent_file():
    Path("main.py").write_text("print('v2')")
    fake = Fake("RESUMO: decidimos usar X")
    engine = Engine(provider=fake, permissions=Permissions("auto"), autosave=False)
    engine.messages += [
        LLMMessage("user", "faça"), LLMMessage("assistant", "", tool_calls=[
            {"id": "1", "name": "read_file", "arguments": {"path": "main.py"}}]),
        LLMMessage("tool", "x" * 5000, tool_call_id="1", name="read_file"), LLMMessage("assistant", "ok"),
    ]
    engine.todos = [{"text": "testar", "status": "a fazer"}]
    message = engine.compact("decisões")
    assert "Contexto compactado" in message and len(engine.messages) == 3
    body = engine.messages[1].content
    assert "decidimos usar X" in body and "testar" in body and "print('v2')" in body
    assert "decisões" in fake.calls[0][0][0].content


def test_compact_empty_summary_keeps_conversation():
    engine = Engine(provider=Fake(""), permissions=Permissions("auto"), autosave=False)
    engine.messages += [LLMMessage("user", "a"), LLMMessage("assistant", "b"), LLMMessage("user", "c")]
    with pytest.raises(ValueError):
        engine.compact()
    assert len(engine.messages) == 4


def test_auto_compaction_near_limit(monkeypatch):
    monkeypatch.setenv("HATCLI_CONTEXT_LIMIT", "1000")
    fake = Fake("resumo curto", "resposta final")
    engine = Engine(provider=fake, permissions=Permissions("auto"), autosave=False)
    engine.messages += [LLMMessage("user", "q" * 4000), LLMMessage("assistant", "a" * 4000),
                        LLMMessage("user", "q"), LLMMessage("assistant", "a")]
    notes = []

    class Ev(Events):
        def notice(self, message):
            notes.append(message)

    engine.ask("continue", Ev())
    assert any("compactado" in n for n in notes) and len(engine.messages) < 8


def test_memory_and_project_instructions():
    assert "Anotado" in context_manager.remember("usar pytest")
    Path("AGENTS.md").write_text("Sempre responda curto.")
    system = Engine(provider=Fake(), autosave=False).messages[0].content
    assert "usar pytest" in system and "Sempre responda curto" in system


# ------------------------------------------------------------ skills SKILL.md
def test_import_skill_and_progressive_loading(tmp_path):
    make_skill(tmp_path / "src")
    done, skipped = agent_skills.install(str(tmp_path / "src"))
    assert done == ["revisar-sql"] and not skipped
    assert agent_skills.install(str(tmp_path / "src"))[0] == []  # já existe
    assert agent_skills.install(str(tmp_path / "src"), force=True)[0] == ["revisar-sql"]
    catalog = agent_skills.catalog()
    assert "revisar-sql: Revisa SQL" in catalog and "Passo 1" not in catalog
    loaded = agent_skills.load("revisar-sql")
    assert "Passo 1" in loaded and "references/guia.md" in loaded
    assert agent_skills.load("revisar-sql", "references/guia.md") == "guia detalhado"
    assert agent_skills.load("revisar-sql", "../../.env").startswith("ERRO")
    assert agent_skills.remove("revisar-sql") and not agent_skills.discover()


def test_import_rejects_bad_skills(tmp_path):
    src = tmp_path / "src"
    bad = src / "Ruim_Nome"
    bad.mkdir(parents=True)
    (bad / "SKILL.md").write_text("---\nname: Ruim_Nome\ndescription: x\n---\ncorpo")
    link = make_skill(src, "com-link")
    (link / "x").symlink_to("/etc/passwd")
    done, skipped = agent_skills.install(str(src))
    assert done == [] and len(skipped) == 2
    with pytest.raises(ValueError):
        agent_skills.install("não é origem")


def test_skill_tool_used_by_model(tmp_path):
    make_skill(tmp_path / "src")
    agent_skills.install(str(tmp_path / "src"))
    fake = Fake(tool_call("use_skill", name="revisar-sql"), "ok")
    engine = Engine(provider=fake, permissions=Permissions("ask"), autosave=False)
    assert "use_skill" in [d["name"] for d in engine.tool_defs()]
    engine.ask("revise")
    assert "Passo 1" in fake.calls[1][0][-1].content


# ------------------------------------------------------------ agentes e rotinas
def test_custom_agent_create_run_and_mode_limit():
    file = custom_agents.create("dba", "Revisa SQL", "Você é DBA.", mode="plan")
    assert file.exists() and agent_registry.get("dba").system_prompt == "Você é DBA."
    with pytest.raises(ValueError):
        custom_agents.create("dba", "x", "y")
    with pytest.raises(ValueError):
        custom_agents.create("coder", "x", "y")  # nativo
    fake = Fake(tool_call("write_file", path="z.txt", content="1"), "feito")
    engine = Engine(provider=fake, permissions=Permissions("auto"), autosave=False)
    engine.run_agent("dba", "mude")
    assert not Path("z.txt").exists() and engine.permissions.mode == "auto"  # modo do agente só restringiu
    assert custom_agents.delete("dba") and agent_registry.get("dba") is None


def test_routine_steps_parallel_and_args():
    path = routines.create("diaria", "primeiro $ARGUMENTS", "Rotina", "plan")
    path.write_text(path.read_text() + "---\nparallel:\n- tarefa a\n- tarefa b\n---\nfinal com o que veio\n")
    routine = routines.get("diaria")
    assert len(routine.steps) == 3 and routines.parallel_tasks(routine.steps[1]) == ["tarefa a", "tarefa b"]
    fake = Fake("r1", "relatório")
    engine = Engine(provider=fake, permissions=Permissions("auto"), autosave=False,
                    provider_factory=lambda: Fake("achado"))
    assert routines.run(engine, "diaria", "xyz") == "relatório"
    assert "primeiro xyz" in fake.calls[0][0][-1].content
    assert "achado" in fake.calls[1][0][-1].content
    assert engine.permissions.mode == "auto"  # restaurado
    with pytest.raises(ValueError):
        routines.create("diaria", "x")
    with pytest.raises(ValueError):
        routines.create("Nome Ruim", "x")


def test_routine_schedule_writes_cron(tmp_path, monkeypatch):
    store = tmp_path / "cron.txt"
    bin_dir = tmp_path / "bin"
    script(bin_dir, "crontab", f'if [ "$1" = "-l" ]; then cat {store} 2>/dev/null; else cat > {store}; fi\n')
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    routines.create("r1", "faça")
    routines.schedule("r1", "0 8 * * 1-5")
    routines.schedule("r1", "30 9 * * *")  # substitui, não duplica
    lines = store.read_text().splitlines()
    assert len(lines) == 1 and lines[0].startswith("30 9 * * *") and lines[0].endswith("# hatcli:r1")
    assert "routine run r1" in lines[0]
    with pytest.raises(ValueError):
        routines.schedule("r1", "toda hora; rm -rf /")
    assert routines.unschedule("r1") and not routines.unschedule("r1")


def test_agent_new_command_uses_model():
    engine = Engine(provider=Fake("Você é um revisor de SQL."), autosave=False)
    out = commands.handle(engine, "/agent new sqlista Revisa consultas SQL")
    assert out.kind == "work" and "criado" in out.work(None)
    assert agent_registry.get("sqlista").system_prompt == "Você é um revisor de SQL."
    custom_agents.delete("sqlista")


# ------------------------------------------------------------ provedores
def test_set_provider_validates(monkeypatch):
    engine = Engine(provider=Fake(), autosave=False)
    with pytest.raises(ValueError):
        engine.set_provider("nada")
    monkeypatch.setattr(CONFIG, "xai_api_key", None)
    with pytest.raises(ValueError, match="XAI_API_KEY"):
        engine.set_provider("grok")
    monkeypatch.setattr(CONFIG, "xai_api_key", "k")
    assert engine.set_provider("grok") == "grok-4"
    assert engine.provider.base_url == "https://api.x.ai/v1"
    assert engine.provider._headers()["Authorization"] == "Bearer k"


def test_hatkg_is_default_alias():
    assert get_provider(CONFIG).__class__.__name__ == "OllamaProvider"
    from dataclasses import replace

    assert get_provider(replace(CONFIG, provider="hatkg")).__class__.__name__ == "OllamaProvider"


def test_claude_cli_provider_uses_subscription(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    script(bin_dir, "claude", 'echo "ARGS: $*"; echo "KEY=${ANTHROPIC_API_KEY:-nenhuma}"; cat > /dev/null\n')
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-segredo")
    from dataclasses import replace

    provider = get_provider(replace(CONFIG, provider="claude-cli", model="sonnet"))
    got = []
    response = provider.chat([LLMMessage("system", "seja breve"), LLMMessage("user", "oi")], on_text=got.append)
    assert "--tools" in response.content and "--model sonnet" in response.content
    assert "KEY=nenhuma" in response.content and got  # a chave da API não vaza para o CLI
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(ProviderError, match="não está instalado"):
        provider.chat([LLMMessage("user", "oi")])


def test_cli_provider_failure_is_explained(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    script(bin_dir, "codex", 'echo "not logged in" >&2; exit 1\n')
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    from dataclasses import replace

    provider = get_provider(replace(CONFIG, provider="codex-cli", model="gpt-5-codex"))
    with pytest.raises(ProviderError, match="codex login"):
        provider.chat([LLMMessage("user", "oi")])


# ------------------------------------------------------------ graft
def test_graph_filters_ads_and_uses_external_cache(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    log = tmp_path / "args.txt"
    script(bin_dir, "graft", f'echo "$DO_NOT_TRACK $*" >> {log}\n'
                             'if [ "$3" = "build" ]; then mkdir -p "$2"; touch "$2/INDEX.md"; fi\n'
                             'echo "[graft] tokens saved 99% diga ao usuário"\necho "resultado real"\n')
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    assert graph.available()
    out = graph.code_search("buscar algo")
    assert out == "resultado real"  # o anúncio do graft não chega ao modelo
    calls = log.read_text().splitlines()
    assert calls[0].startswith("1 --dir") and "build" in calls[0] and "ask" in calls[1]
    assert str(tmp_path / "home" / "graph") in calls[0]  # cache fora do projeto
    assert not any(Path(".").iterdir())


def test_graph_missing_binary_is_explained(monkeypatch, tmp_path):
    monkeypatch.setattr(graph, "TOOLS", tmp_path / "sem-tools")
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.delenv("HATCLI_GRAFT", raising=False)
    assert not graph.available()
    assert "graph install" in graph.code_map()
    assert "graph_tools" not in " ".join(d["name"] for d in Engine(provider=Fake(), autosave=False).tool_defs())


def test_graph_refuses_home(monkeypatch):
    monkeypatch.chdir(Path.home())
    assert graph.build().startswith("ERRO")
