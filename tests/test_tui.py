from pathlib import Path

from conftest import Fake, tool_call

from hatcli.tui.app import HatTUIApp
from hatcli.tui.screens import Permission, Picker
from hatcli.tui.widgets import AssistantMessage, Prompt, ToolCard, UserMessage


async def settle(app, pilot, until=None):
    for _ in range(100):
        await pilot.pause(0.05)
        if until() if until else not app.busy:
            return
    raise AssertionError("tempo esgotado")


async def submit(pilot, app, text):
    app.query_one(Prompt).set_text(text)
    await pilot.pause()
    app.query_one(Prompt).post_message(Prompt.Submitted(text))
    await pilot.pause()


async def test_message_with_markup_characters():
    app = HatTUIApp(provider=Fake("**resposta** [ok]"))
    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press(*"oi [/x]", "enter")
        await settle(app, pilot)
        await pilot.pause(0.2)
        assert app.query_one(UserMessage)
        assert app.query_one(AssistantMessage).source == "**resposta** [ok]"
        assert app.query_one(Prompt).text == ""


async def test_permission_denied():
    app = HatTUIApp(provider=Fake(tool_call("run_shell", command="touch nao"), "ok"))
    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("v", "a", "i", "enter")
        await settle(app, pilot, lambda: isinstance(app.screen, Permission))
        await pilot.press("enter")  # foco começa em "Não"
        await settle(app, pilot)
        assert not Path("nao").exists()
        assert app.query_one(ToolCard).state == "fail"


async def test_permission_granted():
    app = HatTUIApp(provider=Fake(tool_call("run_shell", command="touch sim"), "ok"))
    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("v", "a", "i", "enter")
        await settle(app, pilot, lambda: isinstance(app.screen, Permission))
        await pilot.press("s")
        await settle(app, pilot)
        assert Path("sim").exists()


async def test_slash_menu_and_file_completion():
    Path("relatorio.md").write_text("x")
    app = HatTUIApp(provider=Fake())
    async with app.run_test(size=(100, 30)) as pilot:
        prompt = app.query_one(Prompt)
        await pilot.press("/", "h", "e")
        assert prompt.menu_open
        await pilot.press("enter")
        await pilot.pause()
        assert "Comandos" in app.query_one(AssistantMessage).source
        await pilot.press(*"veja @rel", "tab")
        assert prompt.text == "veja @relatorio.md"


async def test_history_newline_and_pickers():
    app = HatTUIApp(provider=Fake("um"))
    async with app.run_test(size=(100, 30)) as pilot:
        prompt = app.query_one(Prompt)
        await pilot.press("a", "enter")
        await settle(app, pilot)
        await pilot.press("up")
        assert prompt.text == "a"
        await pilot.press("ctrl+j", "b")
        assert prompt.text == "a\nb"
        prompt.text = ""
        await pilot.press("ctrl+o")
        await pilot.pause()
        assert isinstance(app.screen, Picker)
        await pilot.press("escape", "ctrl+p")
        await pilot.pause()
        await pilot.press(*"expert", "enter")
        await settle(app, pilot, lambda: isinstance(app.screen, Picker) and app.screen.heading == "Especialistas")
        await pilot.press(*"docker", "enter")
        await pilot.pause()
        assert app.engine.custom_model.name == "especialista-docker"


async def test_quit_while_waiting_for_permission():
    app = HatTUIApp(provider=Fake(tool_call("run_shell", command="true")))
    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("x", "enter")
        await settle(app, pilot, lambda: isinstance(app.screen, Permission))
        app.exit()


async def test_answer_is_shown_after_a_tool():
    app = HatTUIApp(provider=Fake(tool_call("list_files", pattern="*"), "a resposta final"))
    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press("x", "enter")
        await settle(app, pilot)
        await pilot.pause(0.3)
        answer = app.query_one(AssistantMessage)
        assert answer.source == "a resposta final" and answer.region.height > 0


async def test_shift_tab_cycles_modes_and_status_shows_it():
    app = HatTUIApp(provider=Fake())
    async with app.run_test(size=(110, 30)) as pilot:
        seen = []
        for _ in range(4):
            await pilot.press("shift+tab")
            await pilot.pause()
            seen.append(app.engine.permissions.mode)
        assert seen == ["edits", "auto", "plan", "ask"]
        await pilot.press("shift+tab", "shift+tab", "shift+tab")  # edits, auto, plan
        await pilot.pause()
        assert "PLANO" in str(app.query_one("#status").render())


async def test_plan_card_and_work_command():
    from hatcli.tui.widgets import PlanCard

    fake = Fake(tool_call("update_plan", items=["[x] ler", "[ ] testar"]), "plano pronto", "RESUMO")
    app = HatTUIApp(provider=fake, mode="auto")
    async with app.run_test(size=(100, 30)) as pilot:
        await submit(pilot, app, "planeje")
        await settle(app, pilot)
        await pilot.pause(0.2)
        assert "testar" in str(app.query_one(PlanCard).render())
        await submit(pilot, app, "/compact")
        await settle(app, pilot)
        await pilot.pause(0.2)
        assert "compactado" in app.query(AssistantMessage).last().source
        assert len(app.engine.messages) == 3


async def test_copy_last_answer_and_paste(monkeypatch, tmp_path):
    from hatcli import clipboard

    saved = {}
    monkeypatch.setattr(clipboard, "copy", lambda text: saved.setdefault("t", text) or True)
    monkeypatch.setattr(clipboard, "paste", lambda: "colado\ndo sistema")
    app = HatTUIApp(provider=Fake("resposta **importante**"))
    async with app.run_test(size=(100, 30)) as pilot:
        await pilot.press(*"oi", "enter")
        await settle(app, pilot)
        await submit(pilot, app, "/copy")
        assert saved["t"] == "resposta **importante**"
        prompt = app.query_one(Prompt)
        prompt.set_text("")
        prompt.focus()
        await pilot.press("ctrl+v")
        assert prompt.text == "colado\ndo sistema"


def test_clipboard_roundtrip_with_fake_tools(monkeypatch, tmp_path):
    from hatcli import clipboard

    store = tmp_path / "board"
    (tmp_path / "xclip").write_text(
        f'#!/bin/sh\nif [ "$3" = "-o" ]; then cat {store}; else cat > {store}; fi\n')
    (tmp_path / "xclip").chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path) + ":/usr/bin:/bin")
    monkeypatch.setattr(clipboard, "_COPY", [["xclip", "-selection", "clipboard"]])
    monkeypatch.setattr(clipboard, "_PASTE", [["xclip", "-selection", "clipboard", "-o"]])
    assert clipboard.copy("olá")
    assert clipboard.paste() == "olá"


def _save(name, text, cwd, monkeypatch):
    import os as _os

    from hatcli import session
    from hatcli.provider import LLMMessage

    monkeypatch.chdir(cwd)
    session.save_session(name, [LLMMessage("system", "s"), LLMMessage("user", text),
                                LLMMessage("assistant", "ok")], title=text)
    return _os.getcwd()


def test_find_session_by_title_number_and_last(monkeypatch, tmp_path):
    from hatcli import session

    monkeypatch.setenv("HOME", str(tmp_path))
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(); b.mkdir()
    _save("s1", "corrigir login do app", a, monkeypatch)
    _save("s2", "escrever testes do parser", b, monkeypatch)
    monkeypatch.chdir(a)
    assert session.find_session("login") == "s1"
    assert session.find_session("parser") == "s2"      # cai para outras pastas
    assert session.find_session("last") == "s1"        # a desta pasta primeiro
    assert session.find_session("1") == "s1"
    assert session.find_session("nada-disso") == ""
    assert [i["name"] for i in session.list_infos(str(a))] == ["s1"]


async def test_resume_picker_filters_and_resumes(monkeypatch, tmp_path):
    from hatcli.tui.screens import SessionPicker

    monkeypatch.setenv("HOME", str(tmp_path))
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(); b.mkdir()
    _save("s1", "corrigir login do app", a, monkeypatch)
    _save("s2", "escrever testes do parser", b, monkeypatch)
    monkeypatch.chdir(a)
    app = HatTUIApp(provider=Fake("x"))
    async with app.run_test(size=(100, 30)) as pilot:
        await submit(pilot, app, "/resume")
        await pilot.pause(0.2)
        picker = app.screen
        assert isinstance(picker, SessionPicker)
        assert [v[0] for v in picker.visible_items] == ["s1"]      # só a pasta atual
        await pilot.press("ctrl+g")
        assert {v[0] for v in picker.visible_items} == {"s1", "s2"}
        await pilot.press(*"parser")
        assert [v[0] for v in picker.visible_items] == ["s2"]
        await pilot.press("enter")
        await pilot.pause(0.3)
        assert app.engine.session_name == "s2"
        assert any(m.content == "escrever testes do parser" for m in app.engine.messages)
