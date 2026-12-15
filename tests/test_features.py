import os
import stat
from pathlib import Path

import pytest
from conftest import Fake, tool_call

from hatcli import agent_skills, commands, context_manager, graph, paths, routines
from hatcli.agents import agent_registry
from hatcli.agents import custom as custom_agents
from hatcli.config import CONFIG
from hatcli.engine import Engine, Events
import json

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
    assert agent_skills.remove("revisar-sql")
    assert not [x for x in agent_skills.discover().values() if x.origin not in ("ecc", "receita")]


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


# ------------------------------------------------------------ claude-cli com ferramentas
def _claude_events(*events) -> str:
    import json

    return "".join(json.dumps(e) + "\n" for e in events)


TOOL_TURN = _claude_events(
    {"type": "system", "subtype": "init"},
    {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "vou ler"}}},
    {"type": "assistant", "message": {"id": "m1", "content": [{"type": "text", "text": "vou ler"}]}},
    {"type": "assistant", "message": {"id": "m1", "content": [
        {"type": "tool_use", "id": "t1", "name": "mcp__hatcli__read_file", "input": {"path": "nota.txt"}}]}},
    {"type": "system", "subtype": "permission_denied"},
    {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "is_error": True}]}},
    {"type": "stream_event", "event": {"type": "message_stop"}},
)
FINAL_TURN = _claude_events(
    {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "diz "}}},
    {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "olá"}}},
    {"type": "assistant", "message": {"id": "m2", "content": [{"type": "text", "text": "diz olá"}]}},
    {"type": "result", "subtype": "success", "is_error": False, "result": "diz olá",
     "usage": {"input_tokens": 10, "output_tokens": 3}},
)


def fake_claude(tmp_path, monkeypatch) -> Path:
    """'claude' falso: pede read_file até receber o resultado e depois responde.
    Depois do stream fica parado, para provar que a hatcli encerra o processo."""
    (tmp_path / "tool.jsonl").write_text(TOOL_TURN)
    (tmp_path / "final.jsonl").write_text(FINAL_TURN)
    bin_dir = tmp_path / "bin"
    script(bin_dir, "claude",
           f'echo "$*" >> {tmp_path}/args.txt; echo "KEY=${{ANTHROPIC_API_KEY:-nenhuma}}" >> {tmp_path}/args.txt\n'
           f'cat > {tmp_path}/stdin.txt\n'
           f'if grep -q "Resultado de read_file" {tmp_path}/stdin.txt; then cat {tmp_path}/final.jsonl; '
           f'else cat {tmp_path}/tool.jsonl; sleep 30; fi\n')
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-segredo")
    return tmp_path


def test_claude_cli_returns_tool_calls_and_stops_claude(tmp_path, monkeypatch):
    import time
    from dataclasses import replace

    from hatcli.provider import LLMTool

    fake_claude(tmp_path, monkeypatch)
    provider = get_provider(replace(CONFIG, provider="claude-cli", model="sonnet"))
    tools = [LLMTool("read_file", "Lê um arquivo", {"type": "object", "properties": {"path": {"type": "string"}}})]
    got = []
    started = time.monotonic()
    response = provider.chat([LLMMessage("user", "leia nota.txt")], tools=tools, on_text=got.append)
    assert time.monotonic() - started < 10  # não esperou o 'sleep 30'
    assert response.tool_calls == [{"id": "t1", "name": "read_file", "arguments": {"path": "nota.txt"}}]
    assert response.content == "vou ler" and got == ["vou ler"]  # texto não sai duplicado
    args = (tmp_path / "args.txt").read_text()
    assert "--mcp-config" in args and "--strict-mcp-config" in args and "--tools  " in args
    assert "KEY=nenhuma" in args


def test_claude_cli_tool_loop_through_engine(tmp_path, monkeypatch):
    from hatcli.config import CONFIG as cfg

    fake_claude(tmp_path, monkeypatch)
    monkeypatch.setattr(cfg, "provider", "claude-cli")
    monkeypatch.setattr(cfg, "model", "sonnet")
    Path("nota.txt").write_text("conteúdo secreto da nota")
    engine = Engine(provider=get_provider(cfg), permissions=Permissions("auto"))
    answer = engine.ask("leia nota.txt")
    assert answer == "diz olá"
    sent = (tmp_path / "stdin.txt").read_text()
    assert 'Assistente chamou read_file({"path": "nota.txt"})' in sent
    assert "conteúdo secreto da nota" in sent  # a hatcli executou a ferramenta e devolveu o resultado


def test_claude_cli_error_result_is_explained(tmp_path, monkeypatch):
    from dataclasses import replace

    from hatcli.provider import LLMTool

    bin_dir = tmp_path / "bin"
    (tmp_path / "err.jsonl").write_text(_claude_events(
        {"type": "result", "subtype": "error", "is_error": True, "result": "Invalid API key · Please run /login"}))
    script(bin_dir, "claude", f"cat > /dev/null; cat {tmp_path}/err.jsonl\n")
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    provider = get_provider(replace(CONFIG, provider="claude-cli", model="sonnet"))
    with pytest.raises(ProviderError, match="/login"):
        provider.chat([LLMMessage("user", "oi")], tools=[LLMTool("read_file", "", {})])


def test_claude_bridge_lists_tools(tmp_path):
    import json
    import subprocess
    import sys

    from hatcli.cli_provider import BRIDGE

    defs = tmp_path / "tools.json"
    defs.write_text(json.dumps([{"name": "read_file", "description": "Lê", "parameters": {"type": "object"}}]))
    requests = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "read_file"}}]
    out = subprocess.run([sys.executable, "-I", str(BRIDGE), str(defs)], capture_output=True, text=True,
                         input="".join(json.dumps(r) + "\n" for r in requests), timeout=20).stdout
    replies = [json.loads(line) for line in out.splitlines()]
    assert [r["id"] for r in replies] == [1, 2, 3]
    assert replies[0]["result"]["protocolVersion"] == "2025-06-18"
    assert replies[1]["result"]["tools"][0]["name"] == "read_file"
    assert replies[2]["result"]["isError"] is True  # quem executa é a hatcli


def test_recover_text_calls_variants():
    from hatcli.provider import recover_text_calls

    names = {"run_shell", "read_file"}
    plain = '{"name": "run_shell", "arguments": {"command": "ls"}}'
    assert recover_text_calls(plain, names)[0]["arguments"] == {"command": "ls"}
    assert recover_text_calls("```json\n" + plain + "\n```", names)
    assert recover_text_calls(f"<tool_call>{plain}</tool_call>", names)
    assert recover_text_calls('{"function": {"name": "read_file", "arguments": "{\\"path\\": \\"a\\"}"}}', names)[0]["arguments"] == {"path": "a"}
    assert len(recover_text_calls("[" + plain + "," + plain + "]", names)) == 2
    # texto comum, nome desconhecido ou texto ao redor: não é chamada
    assert recover_text_calls("Vou rodar " + plain, names) == []
    assert recover_text_calls('{"name": "apagar_tudo", "arguments": {}}', names) == []
    assert recover_text_calls('{"nome": "x"}', names) == []
    assert recover_text_calls("", names) == []


def test_engine_runs_tool_call_written_as_text(isolated):
    (isolated / "a.txt").write_text("conteudo secreto")
    fake = Fake('{"name": "read_file", "arguments": {"path": "a.txt"}}', "O arquivo diz: conteudo secreto")
    engine = Engine(provider=fake, autosave=False)
    engine.ask("leia a.txt")
    tool_msgs = [m for m in engine.messages if m.role == "tool"]
    assert tool_msgs and "conteudo secreto" in tool_msgs[0].content
    assert engine.messages[-1].content.startswith("O arquivo diz")


def test_claude_cli_stall_is_retried_then_reported(monkeypatch, tmp_path):
    from hatcli import cli_provider
    from hatcli.config import CONFIG
    from hatcli.provider import LLMMessage, ProviderError

    fake = tmp_path / "claude"
    marker = tmp_path / "tentou"
    fake.write_text(f'#!/bin/sh\nif [ ! -f {marker} ]; then touch {marker}; sleep 60; fi\n'
                    'echo \'{"type":"result","result":"ok depois do retry","usage":{}}\'\n')
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    monkeypatch.setattr(cli_provider, "IDLE_LIMIT", 1)
    provider = cli_provider.ClaudeCliProvider(CONFIG)

    class T:
        name, description, parameters = "x", "d", {"type": "object", "properties": {}}

    reply = provider.chat([LLMMessage("system", "s"), LLMMessage("user", "oi")], tools=[T()])
    assert reply.content == "ok depois do retry"

    marker.unlink()
    (tmp_path / "claude").write_text("#!/bin/sh\nsleep 60\n")
    try:
        provider.chat([LLMMessage("user", "oi")], tools=[T()])
        raise AssertionError("devia falhar")
    except ProviderError as exc:
        assert "sem responder" in str(exc)


def test_new_skill_is_available_in_same_conversation(isolated):
    from hatcli import paths

    skill = paths.home() / "skills" / "minha-skill"
    body = json.dumps({"path": str(skill / "SKILL.md"), "content":
                       "---\nname: minha-skill\ndescription: faz coisas de teste\n---\nPasso 1."})
    fake = Fake(LLMResponse("", [{"id": "c1", "name": "write_file", "arguments": json.loads(body)}]), "pronto")
    engine = Engine(provider=fake, permissions=Permissions("auto"), autosave=False)
    assert "minha-skill" not in engine.messages[0].content
    engine.ask("crie a skill")
    assert "minha-skill" in engine.messages[0].content
    assert "Como trabalhar" in engine.messages[0].content and str(paths.home() / "skills") in engine.messages[0].content


def test_silent_end_after_tools_is_nudged_once(isolated):
    (isolated / "a.txt").write_text("x")
    fake = Fake(tool_call("read_file", path="a.txt"), "", "Li o arquivo: x")
    engine = Engine(provider=fake, autosave=False)
    assert engine.ask("leia a.txt") == "Li o arquivo: x"
    assert not any(m.content.startswith("Resuma em poucas linhas") for m in engine.messages)
    # sem ferramentas, uma resposta vazia não dispara o empurrão
    fake2 = Fake("")
    assert Engine(provider=fake2, autosave=False).ask("oi") == ""
    assert len(fake2.calls) == 1


def test_graph_saving_is_counted_and_reported(isolated, monkeypatch):
    big = isolated / "grande.py"
    big.write_text("def f():\n    pass\n" * 2000)          # ~9k tokens
    monkeypatch.setattr(graph, "code_outline", lambda path: "def f()")
    monkeypatch.setattr(graph, "available", lambda: True)
    fake = Fake(tool_call("code_outline", path="grande.py"), "ok", "fim")
    engine = Engine(provider=fake, permissions=Permissions("auto"), autosave=False)
    assert engine.graph_report() == (0, 0)
    engine.ask("estrutura de grande.py")
    avoided, percent = engine.graph_report()
    assert avoided > 5000 and percent > 0
    from hatcli import commands
    assert "tokens evitados" in commands._context(engine)
    engine.new_session()
    assert engine.graph_standing == 0


def test_ecc_bundle_is_discovered_without_flooding_the_prompt(isolated):
    skills = agent_skills.discover()
    ecc = [s for s in skills.values() if s.origin == "ecc"]
    assert len(ecc) >= 300
    text = agent_skills.catalog()
    assert "find_skills" in text and len(text) < 800        # não lista 300 skills no prompt
    found = agent_skills.search("accessibility wcag")
    assert "accessibility" in found
    assert "ecc" in found and "Nenhuma" not in found
    assert "Nenhuma skill" in agent_skills.search("zzzxyzqq")
    names = [d["name"] for d in Engine(provider=Fake(), autosave=False).tool_defs()]
    assert "find_skills" in names and "use_skill" in names
    assert "Skill accessibility" in agent_skills.load("accessibility")


def test_user_skill_overrides_ecc_and_switch_disables_bundle(isolated, monkeypatch):
    folder = paths.home() / "skills" / "accessibility"
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text("---\nname: accessibility\ndescription: minha versão\n---\ncorpo meu")
    assert agent_skills.discover()["accessibility"].origin == "hatcli"
    monkeypatch.setenv("HATCLI_ECC", "0")
    assert all(s.origin != "ecc" for s in agent_skills.discover().values())
    assert any(s.origin == "receita" for s in agent_skills.discover().values())      # as receitas não dependem do ECC
    assert "find_skills" in [d["name"] for d in Engine(provider=Fake(), autosave=False).tool_defs()]


def test_ecc_agents_loaded_read_only_when_tools_have_no_write(isolated):
    from hatcli.agents import custom
    from hatcli.agents.registry import agent_registry

    assert custom.load() >= 60
    architect = agent_registry.get("a11y-architect")             # tools: Read, Write, Edit, Grep, Glob
    assert architect and architect.mode == ""
    readonly = [a for a in agent_registry.list() if getattr(a, "custom", False) and a.mode == "plan"]
    assert readonly                                               # agentes sem Write/Bash viram só-leitura
    assert agent_registry.get("coder") and not getattr(agent_registry.get("coder"), "custom", False)


def test_skill_search_cli_and_listing_shows_all(isolated):
    from typer.testing import CliRunner

    from hatcli.cli import app

    out = CliRunner().invoke(app, ["skill", "search", "accessibility wcag"]).output
    assert "accessibility" in out and "ecc" in out
    listed = commands._listing("skills")
    assert "(ecc)" in listed and listed.count("\n") >= 328          # lista TODAS, inclusive as do pacote


def test_find_skills_allowed_in_plan_mode(isolated):
    fake = Fake(tool_call("find_skills", query="accessibility wcag"), "ok")
    engine = Engine(provider=fake, permissions=Permissions("plan"), autosave=False)
    engine.ask("procure uma skill de acessibilidade")
    tool = next(m for m in engine.messages if m.role == "tool")
    assert "accessibility" in tool.content and "Modo plano" not in tool.content


def test_find_agents_and_named_subagents(isolated, monkeypatch):
    custom_agents.load()
    found = agent_registry.search("accessibility wcag")
    assert found and "a11y" in found[0].name
    # o modelo busca e delega a um especialista, que roda em modo plano (só leitura)
    fake = Fake(
        LLMResponse("", [{"id": "c1", "name": "find_agents", "arguments": {"query": "accessibility"}}]),
        LLMResponse("", [{"id": "c2", "name": "spawn_agents",
                          "arguments": {"tasks": ["audite a tela de login"], "agents": ["a11y-architect"]}}]),
        "resposta final")
    engine = Engine(provider=fake, permissions=Permissions("plan"), autosave=False)
    monkeypatch.setattr(engine, "provider_factory", lambda: Fake("achado do especialista"))
    engine.ask("revise a acessibilidade")
    tools = [m.content for m in engine.messages if m.role == "tool"]
    assert "a11y-architect" in tools[0]
    assert "Subagente 1 (a11y-architect)" in tools[1] and "achado do especialista" in tools[1]
    names = [d["name"] for d in engine.tool_defs()]
    assert "find_agents" in names and "Especialistas" in engine.messages[0].content
    # nome inexistente é recusado com orientação
    assert "ERRO: especialista desconhecido" in engine.run_parallel(["x"], None, ["nao-existe"])


ROUTES = [
    ("audite a acessibilidade desta tela de login", "a11y-architect"),
    ("revise este código python", "python-reviewer"),
    ("review my Go code for concurrency issues", "go-reviewer"),
    ("faça uma revisão de segurança do meu endpoint de login", "security-reviewer"),
    ("tem um problema de injeção de SQL e XSS nessa API, ajude a corrigir", "security-reviewer"),
    ("otimize essa consulta SQL do postgres que está lenta", "database-reviewer"),
    ("a compilação do meu projeto rust falha", "rust-build-resolver"),
    ("o app está lento, analise o desempenho", "performance-optimizer"),
    ("meu roteador não acessa a internet, diagnostique a rede", "network-troubleshooter"),
    ("atualize a documentação do projeto", "doc-updater"),
    ("escreva testes primeiro com TDD para esta função", "tdd-guide"),
    ("revise este código", "code-reviewer"),
    ("simplifique este código para ficar mais legível", "code-simplifier"),
]
NO_ROUTE = ["oi", "tudo bem?", "explique o que é uma lista em python", "crie um script que soma dois numeros",
            "leia o arquivo main.py e me diga o que ele faz", "qual a diferença entre git merge e rebase",
            "rode os testes", "corrija o typo na linha 3 do README", "explique como funciona o git", "/help"]


def test_router_picks_the_right_specialist_and_stays_quiet_otherwise(isolated):
    from hatcli import router

    custom_agents.load()
    for text, want in ROUTES:
        chosen = router.pick(text)
        assert chosen and chosen.name == want, (text, chosen and chosen.name, router.rank(text, 3))
    for text in NO_ROUTE:
        assert router.pick(text) is None, (text, router.rank(text, 2))


def test_engine_applies_specialist_automatically_and_can_be_switched_off(isolated):
    custom_agents.load()
    fake = Fake("achados", "resposta normal")
    engine = Engine(provider=fake, permissions=Permissions("edits"), autosave=False)
    notes = []

    class Ev(Events):
        def notice(self, text):
            notes.append(text)

    engine.ask("audite a acessibilidade desta tela de login", Ev())
    assert engine.active_specialist == "a11y-architect"
    assert any("Especialista escolhido: a11y-architect" in n for n in notes)
    sent = " ".join(m.content for m in fake.calls[0][0])
    assert "Accessibility Architect" in sent                       # a persona foi aplicada
    assert engine.permissions.mode == "edits"                      # a escolha automática não restringe permissões

    engine.auto_agent = False
    engine.ask("audite a acessibilidade desta tela de login", Ev())
    assert engine.active_specialist == ""
    assert "Accessibility Architect" not in " ".join(m.content for m in fake.calls[1][0][-1:])


def test_specialist_toggle_command_persists(isolated):
    from hatcli.config import read_values

    engine = Engine(provider=Fake(), autosave=False)
    assert engine.auto_agent
    assert "desligada" in commands.handle(engine, "/especialista off").text
    assert engine.auto_agent is False and read_values().get("HATCLI_AUTO_AGENT") == "0"
    assert "ligada" in commands.handle(engine, "/especialista on").text
    assert engine.auto_agent and read_values().get("HATCLI_AUTO_AGENT") == "1"
    assert "ligada" in commands.handle(engine, "/especialista").text
    assert commands.handle(engine, "/especialista xyz").text.startswith("Use:")


def test_subagents_and_explicit_instructions_never_auto_route(isolated):
    custom_agents.load()
    sub = Engine(provider=Fake("ok"), autosave=False, subagent=True)
    assert sub.auto_agent is False
    explicit = Engine(provider=Fake("ok"), autosave=False)
    explicit.ask("audite a acessibilidade desta tela de login", instructions="Atue como X")
    assert explicit.active_specialist == ""
