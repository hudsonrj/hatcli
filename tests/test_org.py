import json
import zipfile

import pytest
from typer.testing import CliRunner

from conftest import Fake
from hatcli import org
from hatcli.cli import app
from hatcli.engine import Engine, Events
from hatcli.models.rag import LightRAG, extract_text, get_rag
from hatcli.models.registry import model_registry

runner = CliRunner()


def run(*args):
    result = runner.invoke(app, list(args))
    assert result.exit_code == 0, result.output
    return result.output


@pytest.fixture
def docs(tmp_path):
    folder = tmp_path / "docs-conciliacao"
    folder.mkdir()
    (folder / "prazos.md").write_text("O prazo máximo para conciliar as contas é de 5 dias úteis após o extrato.\n"
                                      "Divergências acima de R$ 10.000 exigem aprovação do controller.")
    return folder


@pytest.fixture
def acme(docs):
    run("org", "init", "Acme Ltda", "-d", "Indústria de embalagens")
    run("org", "area", "add", "financeiro")
    run("org", "topic", "add", "financeiro", "conciliacao", "--docs", str(docs))
    return "acme-ltda.financeiro.conciliacao"


def test_hierarchy_creates_one_specialist_per_layer(acme):
    names = {m.name for m in model_registry.list()}
    assert {"acme-ltda", "acme-ltda.financeiro", acme} <= names


def test_specialist_inherits_company_area_and_topic(acme):
    config = model_registry.get(acme).config
    assert "Acme Ltda" in config.system_prompt and "financeiro" in config.system_prompt
    assert "Indústria de embalagens" in config.system_prompt
    assert any("dados pessoais" in r for r in config.rules)                # regra da empresa
    assert any("movem dinheiro" in r for r in config.rules)                # regra da área (modelo financeiro)
    company_only = model_registry.get("acme-ltda").config
    assert not any("movem dinheiro" in r for r in company_only.rules)       # herança é só de cima para baixo


def test_short_names_and_slash_paths_resolve(acme):
    assert model_registry.get("financeiro/conciliacao").name == acme
    assert model_registry.get("conciliacao").name == acme
    assert model_registry.get("financeiro").name == "acme-ltda.financeiro"
    assert model_registry.get("nao-existe") is None


def test_topic_overrides_glossary_and_base_model(acme):
    layer = org.find("acme-ltda.financeiro")
    layer.data.update({"glossary": {"DRE": "demonstração do resultado"}, "base_model": "modelo-area"})
    org._write(layer.file, layer.data)
    topic = org.find(acme)
    topic.data.update({"glossary": {"DRE": "versão do assunto"}, "base_model": "modelo-assunto", "temperature": 0.1})
    org._write(topic.file, topic.data)
    config = model_registry.get(acme).config
    assert "versão do assunto" in config.system_prompt and "demonstração do resultado" not in config.system_prompt
    assert config.base_model == "modelo-assunto" and config.temperature == 0.1


def test_search_uses_documents_of_all_layers_most_specific_first(acme, tmp_path):
    company_docs = org.org_dir() / "docs"
    (company_docs / "geral.md").write_text("Reembolso de viagem exige aprovação prévia do gestor em 48 horas.")
    rag = get_rag(acme)
    assert "5 dias úteis" in rag.get_context("prazo para conciliar as contas")
    context = rag.get_context("reembolso de viagem aprovação")
    assert "gestor" in context and "geral.md" in context                    # documento da empresa chega ao assunto
    assert get_rag("acme-ltda.financeiro") is not None                       # área herda os da empresa


def test_engine_sends_retrieved_chunks_and_system_prompt(acme):
    fake = Fake("Conforme [prazos.md], são 5 dias úteis.")
    engine = Engine(provider=fake, custom_model="financeiro/conciliacao", autosave=False)
    engine.ask("qual o prazo máximo para conciliar as contas?")
    sent = " ".join(m.content for m in fake.calls[0][0])
    assert "assistente interno de Acme Ltda / financeiro / conciliacao" in sent
    assert "5 dias úteis" in sent and "TRECHOS RELEVANTES" in sent


def test_index_is_incremental(acme, docs):
    assert "em dia" in run("org", "index", "conciliacao")
    (docs / "novo.md").write_text("Fechamento ocorre no quinto dia útil de cada mês.")
    assert "1 novos" in run("org", "index", "conciliacao")
    (docs / "prazos.md").write_text("Prazo de conciliação agora é de 3 dias úteis.")
    out = run("org", "index", "conciliacao")
    assert "1 alterados" in out
    (docs / "novo.md").unlink()
    assert "1 removidos" in run("org", "index", "conciliacao")
    context = get_rag(acme).get_context("prazo conciliação")
    assert "3 dias úteis" in context and "5 dias úteis" not in context


def test_copy_option_puts_documents_inside_the_org_folder(docs):
    run("org", "init", "Beta")
    run("org", "area", "add", "juridico")
    run("org", "topic", "add", "juridico", "contratos", "--docs", str(docs), "--copiar")
    assert (org.org_dir() / "areas/juridico/topics/contratos/docs/docs-conciliacao/prazos.md").is_file()
    assert "sources" not in org.find("beta.juridico.contratos").data


def test_area_templates_and_unknown_template(docs):
    run("org", "init", "Beta")
    run("org", "area", "add", "rh")
    assert any("dados pessoais ou salários" in r for r in model_registry.get("beta.rh").config.rules)
    assert "desconhecido" in runner.invoke(app, ["org", "area", "add", "x", "--modelo", "nada"]).output
    assert runner.invoke(app, ["org", "topic", "add", "inexistente", "t"]).exit_code == 1
    assert runner.invoke(app, ["org", "init", "Outra"]).exit_code == 1       # já existe


def test_project_folder_org_takes_priority(tmp_path, monkeypatch):
    project = tmp_path / "repo"
    (project / ".hatcli-org").mkdir(parents=True)
    (project / ".hatcli-org" / "org.yml").write_text("name: Gama\ndescription: x\n")
    sub = project / "src"
    sub.mkdir()
    monkeypatch.chdir(sub)
    assert org.org_dir() == project / ".hatcli-org"
    assert model_registry.get("gama") is not None
    monkeypatch.setenv("HATCLI_ORG", str(tmp_path / "outra"))
    assert org.org_dir() == tmp_path / "outra" and not org.exists()


def test_broken_yaml_is_reported_not_fatal(acme):
    (org.org_dir() / "areas/financeiro/area.yml").write_text("::: não é yaml: [")
    assert model_registry.list()                                              # o resto do sistema segue de pé


def test_draft_fills_only_what_is_empty_and_writes_tests(acme):
    layer = org.find(acme)
    layer.data["instructions"] = "Instrução escrita pela equipe."
    org._write(layer.file, layer.data)
    proposal = {"description": "NOVA descrição", "instructions": "NOVA instrução", "rules": ["Cite o artigo."],
                "glossary": {"controller": "responsável pela aprovação"}, "keywords": ["prazo"],
                "tests": [{"pergunta": "Qual o prazo para conciliar?", "deve_conter": ["5 dias"]}]}
    asked = []

    def ask(prompt):
        asked.append(prompt)
        return "claro!\n" + json.dumps(proposal, ensure_ascii=False)

    layer = org.find(acme)
    changed = org.apply_draft(layer, org.draft(layer, ask))
    assert "prazos.md" in asked[0] and "5 dias úteis" in asked[0]             # o modelo viu os documentos
    fresh = org.find(acme)
    assert fresh.data["instructions"] == "Instrução escrita pela equipe."      # não sobrescreve o que a equipe escreveu
    assert fresh.data["description"] == "Conciliação bancária e contábil"      # idem para a descrição já preenchida
    assert "Cite o artigo." in fresh.data["rules"] and fresh.data["glossary"] == {"controller": "responsável pela aprovação"}
    assert "tests.yml" in changed and org.load_tests(fresh)[0]["deve_conter"] == ["5 dias"]


def test_draft_rejects_bad_model_output_and_empty_folders(acme):
    layer = org.find(acme)
    with pytest.raises(ValueError, match="JSON"):
        org.draft(layer, lambda _p: "não sei")
    empty = org.add_area("rh")
    with pytest.raises(ValueError, match="documentos"):
        org.draft(empty, lambda _p: "{}")


def test_retrieval_tests_pass_and_fail(acme):
    layer = org.find(acme)
    org._write(layer.folder / "tests.yml", {"testes": [
        {"pergunta": "Qual o prazo para conciliar as contas?", "deve_conter": ["5 dias úteis"]},
        {"pergunta": "Qual o prazo para conciliar as contas?", "deve_conter": ["30 dias"]},
        {"pergunta": "Quem aprova divergências?", "deve_conter": ["CONTROLLER"], "nao_deve_conter": ["diretor"]},
    ]})
    results = org.run_tests(layer)
    assert [r["ok"] for r in results] == [True, False, True]
    assert results[1]["faltou"] == ["30 dias"]
    out = runner.invoke(app, ["org", "test", "conciliacao", "--recuperacao"])
    assert out.exit_code == 1 and "2/3 certas" in out.output


def test_model_based_tests_use_the_answer_function(acme):
    layer = org.find(acme)
    org._write(layer.folder / "tests.yml", {"testes": [{"pergunta": "x?", "deve_conter": ["cinco"]}]})
    assert org.run_tests(layer, lambda q: "São CINCO dias")[0]["ok"]
    assert not org.run_tests(layer, lambda q: "não sei")[0]["ok"]


def _zip(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return path


def test_office_formats_are_readable(tmp_path):
    w = "xmlns:w='http://schemas.openxmlformats.org/wordprocessingml/2006/main'"
    docx = _zip(tmp_path / "a.docx", {"word/document.xml": f"<w:document {w}><w:body><w:p><w:r><w:t>Política de férias</w:t></w:r></w:p>"
                                                           f"<w:p><w:r><w:t>30 dias corridos</w:t></w:r></w:p></w:body></w:document>"})
    text = extract_text(docx)
    assert "Política de férias" in text and "30 dias corridos" in text and "\n" in text
    a = "xmlns:a='http://schemas.openxmlformats.org/drawingml/2006/main'"
    pptx = _zip(tmp_path / "a.pptx", {"ppt/slides/slide2.xml": f"<s {a}><a:t>segundo</a:t></s>",
                                      "ppt/slides/slide1.xml": f"<s {a}><a:t>primeiro</a:t></s>"})
    assert extract_text(pptx).index("primeiro") < extract_text(pptx).index("segundo")
    s = "xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'"
    xlsx = _zip(tmp_path / "a.xlsx", {
        "xl/sharedStrings.xml": f"<sst {s}><si><t>Produto</t></si><si><t>Caixa</t></si></sst>",
        "xl/worksheets/sheet1.xml": f"<worksheet {s}><sheetData><row><c t='s'><v>0</v></c><c><v>10</v></c></row>"
                                    f"<row><c t='s'><v>1</v></c><c><v>25</v></c></row></sheetData></worksheet>"})
    assert "Caixa | 25" in extract_text(xlsx)
    (tmp_path / "m.eml").write_text("From: a@x.com\nTo: b@x.com\nSubject: Reunião\n\nA reunião é às 14h.")
    assert "Reunião" in extract_text(tmp_path / "m.eml") and "14h" in extract_text(tmp_path / "m.eml")
    (tmp_path / "p.html").write_text("<html><script>var x=1</script><body><h1>Título</h1><p>Texto &amp; mais</p></body></html>")
    assert "Título" in extract_text(tmp_path / "p.html") and "var x" not in extract_text(tmp_path / "p.html")
    rag = LightRAG("t")
    assert rag.sync_folders([tmp_path])["novos"] >= 4


def test_expert_command_lists_org_specialists(acme):
    from hatcli import commands

    engine = Engine(provider=Fake(), autosave=False)
    assert acme in commands.handle(engine, "/list experts").text
    commands.handle(engine, "/expert financeiro/conciliacao")
    assert engine.custom_model.name == acme


def test_layers_without_description_are_filled_by_the_draft(docs):
    run("org", "init", "Beta")
    run("org", "area", "add", "operacoes")                                   # sem modelo pronto: descrição vazia
    layer = org.add_topic("operacoes", "logistica", docs=[str(docs)])
    assert layer.data["description"] == ""
    assert model_registry.get("beta.operacoes.logistica").description.endswith("logistica")   # nunca fica vazio
    org.apply_draft(layer, {"description": "Prazos e rotinas de logística"})
    assert org.find("beta.operacoes.logistica").data["description"] == "Prazos e rotinas de logística"


# ---------------------------------------------------------------- 0.5: perfis, receitas, relatórios, roteamento
from hatcli import agent_skills, commands, documents, profiles  # noqa: E402


def test_profiles_change_style_and_hide_the_terminal_for_managers(isolated):
    dev = Engine(provider=Fake(), autosave=False)
    assert dev.profile == "dev" and "run_shell" in [d["name"] for d in dev.tool_defs()]
    out = commands.handle(dev, "/perfil gestor").text
    assert "gestor" in out and "terminal" in out
    assert dev.profile == "gestor"
    names = [d["name"] for d in dev.tool_defs()]
    assert "run_shell" not in names and "save_report" in names and "read_file" in names
    assert "CONCLUSÃO" in dev.messages[0].content and "Gestor" in dev.messages[0].content
    commands.handle(dev, "/perfil analista")
    assert "run_shell" in [d["name"] for d in dev.tool_defs()]                   # analista usa Python no terminal
    assert commands.handle(dev, "/perfil xyz").text.startswith("Perfil desconhecido")
    assert profiles.get("diretoria").key == "gestor" and profiles.get("scrum").key == "projetos"


def test_profile_persists_and_new_engines_start_with_it(isolated, monkeypatch):
    from hatcli.config import CONFIG, read_values

    engine = Engine(provider=Fake(), autosave=False)
    commands.handle(engine, "/perfil projetos")
    assert read_values().get("HATCLI_PROFILE") == "projetos"
    monkeypatch.setattr(CONFIG, "profile", "projetos")
    assert Engine(provider=Fake(), autosave=False).profile == "projetos"


def test_recipes_are_bundled_and_listed_by_profile(isolated):
    names = {s.name for s in agent_skills.recipes()}
    assert {"ata-de-reuniao", "status-report-projeto", "resumo-executivo", "analise-de-dados",
            "comparar-documentos", "auditoria-de-documento"} <= names and len(names) >= 12
    assert "analise-de-dados" in {s.name for s in agent_skills.recipes("analista")}
    assert "analise-de-dados" not in {s.name for s in agent_skills.recipes("projetos")}
    gestor = Engine(provider=Fake(), autosave=False)
    commands.handle(gestor, "/perfil projetos")
    assert "- ata-de-reuniao:" in gestor.messages[0].content                    # a receita do perfil vai no prompt
    assert "- analise-de-dados:" not in gestor.messages[0].content
    assert "ata-de-reuniao" in commands.handle(gestor, "/receitas").text
    assert "Passo" not in agent_skills.catalog() and "save_report" in agent_skills.load("ata-de-reuniao")


def test_save_report_writes_office_files_that_can_be_read_back(isolated, tmp_path):
    md = ("# Status do projeto\n\nSituação: **atenção**.\n\n## Entregas\n| Entrega | Dono | Valor |\n|---|---|---|\n"
          "| API | Ana | 12.5 |\n| Painel | Bruno | 007 |\n\n- risco um\n- risco dois\n\n1. aprovar\n2. contratar\n")
    for ext in ("docx", "xlsx", "html", "csv", "md"):
        assert "salvo" in documents.save(str(tmp_path / f"r.{ext}"), md)
    from hatcli.models.rag import extract_text

    docx = extract_text(tmp_path / "r.docx")
    assert "Status do projeto" in docx and "Ana" in docx and "risco dois" in docx
    xlsx = extract_text(tmp_path / "r.xlsx")
    assert "Entrega | Dono | Valor" in xlsx and "Painel | Bruno | 007" in xlsx
    html = (tmp_path / "r.html").read_text()
    assert "<table>" in html and "<strong>atenção</strong>" in html and "<title>Status do projeto</title>" in html
    assert (tmp_path / "r.csv").read_text(encoding="utf-8-sig").splitlines()[1] == "API;Ana;12.5"
    with pytest.raises(ValueError):
        documents.save(str(tmp_path / "x.pdf"), md)
    with pytest.raises(ValueError):
        documents.save(str(tmp_path / "x.csv"), "sem tabela")


def test_html_escapes_content(tmp_path):
    documents.save(str(tmp_path / "e.html"), "# T\n\n<script>alert(1)</script> & mais")
    assert "<script>alert" not in (tmp_path / "e.html").read_text()


def test_save_report_through_the_engine_respects_modes_and_undo(isolated):
    fake = Fake()
    from hatcli.provider import LLMResponse

    fake.responses = [LLMResponse("", tool_calls=[{"id": "1", "name": "save_report",
                                                   "arguments": {"path": "rel.docx", "content": "# Oi\n\ntexto"}}]),
                      LLMResponse("salvei")]
    from hatcli.security import Permissions

    engine = Engine(provider=fake, permissions=Permissions("edits"), autosave=False)
    engine.ask("faça um relatório")
    assert (isolated / "rel.docx").is_file()                    # modo edits aprova sem perguntar
    engine.undo()
    assert not (isolated / "rel.docx").exists()                 # e dá para desfazer
    plan = Engine(provider=Fake(), permissions=Permissions("plan"), autosave=False)
    assert "save_report" not in [d["name"] for d in plan.tool_defs()]


def _company(docs_by_topic):
    run("org", "init", "Acme")
    for area, topics in docs_by_topic.items():
        run("org", "area", "add", area)
        for topic, text in topics.items():
            folder = org.org_dir() / "src" / topic
            folder.mkdir(parents=True)
            (folder / "doc.md").write_text(text)
            run("org", "topic", "add", area, topic, "--docs", str(folder))


def test_company_topic_is_chosen_automatically_from_the_question(isolated):
    _company({"financeiro": {"reembolso": "Reembolso de viagem: hospedagem limite de R$ 450 por diária, aprovação do gestor.",
                             "conciliacao": "Conciliação bancária: prazo de 5 dias úteis, divergências acima de R$ 10.000 vão ao controller."},
              "rh": {"ferias": "Férias: o colaborador pode parcelar em até três períodos, sendo um de 14 dias corridos."}})
    assert org.route("qual o limite de hospedagem por diária no reembolso de viagem?").title == "reembolso"
    assert org.route("quantos dias úteis tenho para fazer a conciliação bancária?").title == "conciliacao"
    assert org.route("posso parcelar minhas férias em três períodos?").title == "ferias"
    for vague in ("bom dia tudo bem", "escreva um poema sobre o mar", "explique o que é uma lista em python",
                  "qual a capital da França hoje", "oi"):
        assert org.route(vague) is None, vague


def test_engine_uses_company_context_when_routed_and_respects_the_switch(isolated):
    _company({"financeiro": {"reembolso": "Reembolso de viagem: hospedagem limite de R$ 450 por diária, aprovação do gestor."}})
    fake = Fake("R$ 450 [doc.md]", "resposta sem contexto")
    engine = Engine(provider=fake, autosave=False)
    notes = []

    class Ev(Events):
        def notice(self, text):
            notes.append(text)

    engine.ask("qual o limite de hospedagem por diária no reembolso de viagem?", Ev())
    sent = " ".join(m.content for m in fake.calls[0][0])
    assert "R$ 450" in sent and "Contexto da empresa" in sent and any("Consultando" in n for n in notes)
    assert engine.active_specialist == "financeiro/reembolso"
    engine.auto_agent = False
    engine.ask("qual o limite de hospedagem por diária no reembolso de viagem?", Ev())
    assert "Contexto da empresa" not in fake.calls[1][0][-1].content
    explicit = Engine(provider=Fake("ok"), custom_model="financeiro/reembolso", autosave=False)
    explicit.ask("qual o limite de hospedagem por diária no reembolso de viagem?")
    assert explicit.active_specialist == ""                      # quem escolheu à mão não é sobrescrito
