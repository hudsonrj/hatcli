"""Organização: especialistas por empresa, área e assunto.

Uma pasta com arquivos YAML (boa para versionar no git e dividir com o time):

    org.yml                              a empresa: identidade, tom, regras, glossário
    docs/                                documentos de toda a empresa
    areas/<area>/area.yml                uma área (financeiro, jurídico, RH…)
    areas/<area>/docs/
    areas/<area>/topics/<assunto>/topic.yml     um assunto dentro da área
    areas/<area>/topics/<assunto>/docs/
    areas/<area>/topics/<assunto>/tests.yml     perguntas de verificação (opcional)

Cada camada vira um especialista que HERDA as de cima: `acme.financeiro.conciliacao` junta o jeito da empresa,
as regras do financeiro e o conhecimento da conciliação, e busca nos documentos das três camadas (a mais
específica primeiro). Os especialistas aparecem em `/expert`, `hatcli model list` e `hatcli chat -e`.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import yaml

from . import paths
from .config import setting
from .models.base import ModelConfig
from .models.rag import DocumentChunk, LightRAG, extract_text, TEXT_SUFFIXES

ORG_FILE = "org.yml"
LOCAL_DIR = ".hatcli-org"  # pasta do repositório da equipe: tem prioridade sobre a pessoal
FIELDS = ("description", "instructions", "rules", "glossary", "base_model", "skills", "sources", "temperature",
          "keywords")


def slug(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.strip().lower())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", folded).strip("-")[:48]


# ------------------------------------------------------------------ localização
def org_dir() -> Path:
    """HATCLI_ORG, depois `.hatcli-org` na pasta atual (ou acima), depois ~/.hatcli/org."""
    if env := setting("HATCLI_ORG"):
        return Path(env).expanduser()
    here = Path.cwd()
    for folder in (here, *here.parents):
        if (folder / LOCAL_DIR / ORG_FILE).is_file():
            return folder / LOCAL_DIR
    return paths.home() / "org"


def exists() -> bool:
    return (org_dir() / ORG_FILE).is_file()


def _read(file: Path) -> dict:
    try:
        data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise ValueError(f"{file}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{file}: esperava um mapa YAML")
    return data


def _write(file: Path, data: dict) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")


# ------------------------------------------------------------------ camadas
@dataclass
class Layer:
    kind: str  # org | area | topic
    folder: Path
    data: dict
    name: str  # nome do especialista: acme.financeiro.conciliacao
    title: str  # nome curto da camada

    @property
    def file(self) -> Path:
        return self.folder / {"org": ORG_FILE, "area": "area.yml", "topic": "topic.yml"}[self.kind]

    def roots(self) -> list[Path]:
        """Pastas indexadas: docs/ da camada e as `sources` declaradas."""
        found = [self.folder / "docs"]
        for source in self.data.get("sources") or []:
            path = Path(str(source)).expanduser()
            found.append(path if path.is_absolute() else (self.folder / path).resolve())
        return found


def _layer(kind: str, folder: Path, name: str, title: str) -> Layer:
    file = folder / {"org": ORG_FILE, "area": "area.yml", "topic": "topic.yml"}[kind]
    return Layer(kind, folder, _read(file), name, title)


def layers() -> list[Layer]:
    """Empresa, depois cada área e os assuntos dela."""
    base = org_dir()
    if not (base / ORG_FILE).is_file():
        return []
    root = _layer("org", base, "", "")
    root.title = str(root.data.get("name") or base.name)
    root.name = slug(root.title) or "empresa"
    out = [root]
    for area_file in sorted((base / "areas").glob("*/area.yml")):
        area_slug = area_file.parent.name
        area = _layer("area", area_file.parent, f"{root.name}.{area_slug}", area_slug)
        out.append(area)
        for topic_file in sorted((area_file.parent / "topics").glob("*/topic.yml")):
            out.append(_layer("topic", topic_file.parent, f"{area.name}.{topic_file.parent.name}", topic_file.parent.name))
    return out


def chain(layer: Layer, everything: Optional[list[Layer]] = None) -> list[Layer]:
    """Da empresa até a camada (a mais específica por último)."""
    everything = everything if everything is not None else layers()
    by_name = {item.name: item for item in everything}
    parts = layer.name.split(".")
    return [by_name[".".join(parts[:i])] for i in range(1, len(parts) + 1) if ".".join(parts[:i]) in by_name]


# ------------------------------------------------------------------ composição
def _merge_unique(*lists) -> list:
    out: list = []
    for items in lists:
        for item in items or []:
            if item not in out:
                out.append(item)
    return out


def compose(layer: Layer, everything: Optional[list[Layer]] = None) -> ModelConfig:
    """Junta as camadas de cima até esta num único especialista."""
    steps = chain(layer, everything)
    root = steps[0]
    company = root.title
    where = " / ".join([company] + [s.title for s in steps[1:]])
    blocks = [f"Você é o assistente interno de {where}. Responda em português do Brasil."]
    for step in steps:
        heading = {"org": f"Empresa: {company}", "area": f"Área: {step.title}",
                   "topic": f"Assunto: {step.title}"}[step.kind]
        body = "\n".join(x for x in (str(step.data.get("description") or "").strip(),
                                     str(step.data.get("instructions") or "").strip()) if x)
        if body:
            blocks.append(f"## {heading}\n{body}")
    glossary: dict[str, str] = {}
    for step in steps:  # a camada mais específica vence
        glossary.update({str(k): str(v) for k, v in (step.data.get("glossary") or {}).items()})
    if glossary:
        blocks.append("## Glossário (use estes sentidos)\n" + "\n".join(f"- **{k}**: {v}" for k, v in glossary.items()))
    blocks.append("## Como responder com os documentos\n"
                  "Baseie-se nos trechos dos documentos que acompanham a pergunta e cite a fonte entre colchetes, "
                  "como [arquivo]. Se a resposta não estiver neles, diga que não encontrou. Não invente.")
    base_model = next((s.data["base_model"] for s in reversed(steps) if s.data.get("base_model")), "")
    temperature = next((float(s.data["temperature"]) for s in reversed(steps) if s.data.get("temperature") is not None), 0.3)
    description = str(layer.data.get("description") or layer.title)
    if layer.kind != "org":
        description = f"[{where}] {description}"
    return ModelConfig(
        name=layer.name,
        description=description,
        base_model=str(base_model or ""),
        system_prompt="\n\n".join(blocks),
        rules=_merge_unique(*(s.data.get("rules") for s in steps)),
        enabled_skills=_merge_unique(*(s.data.get("skills") for s in steps)),
        temperature=temperature,
    )


def models() -> list[ModelConfig]:
    if not exists():
        return []
    try:
        everything = layers()
        return [compose(item, everything) for item in everything]
    except ValueError as exc:
        print(f"[hatcli] Aviso: organização ignorada: {exc}")
        return []


def resolve(alias: str) -> Optional[str]:
    """`financeiro/conciliacao`, `conciliacao` ou o nome completo → nome do especialista (se único)."""
    if not alias or not exists():
        return None
    wanted = alias.strip().lower().replace("/", ".")
    names = [item.name for item in layers()]
    if wanted in names:
        return wanted
    hits = [n for n in names if n.endswith("." + wanted)]
    return hits[0] if len(hits) == 1 else None


def find(name: str) -> Optional[Layer]:
    return next((item for item in layers() if item.name == name), None)


# ------------------------------------------------------------------ criação
def init(name: str, description: str = "", base_model: str = "") -> Path:
    base = org_dir()
    if (base / ORG_FILE).is_file():
        raise ValueError(f"Já existe uma organização em {base}")
    data: dict = {"name": name, "description": description or f"Assistente interno de {name}.",
                  "instructions": "Seja direto e objetivo. Cite a fonte. Diga quando não souber.",
                  "rules": ["Nunca exponha dados pessoais de clientes ou colaboradores.",
                            "Se a informação não estiver nos documentos, diga que não encontrou."],
                  "glossary": {}}
    if base_model:
        data["base_model"] = base_model
    _write(base / ORG_FILE, data)
    (base / "docs").mkdir(exist_ok=True)
    (base / "areas").mkdir(exist_ok=True)
    return base


def _attach(folder: Path, data: dict, docs: list[str], copy: bool) -> None:
    """Liga pastas de documentos à camada: copia para docs/ ou só referencia onde estão."""
    for doc in docs:
        origin = Path(doc).expanduser()
        if not origin.exists():
            raise ValueError(f"Não encontrado: {doc}")
        if copy:
            target = folder / "docs" / origin.name
            if origin.is_dir():
                shutil.copytree(origin, target, dirs_exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(origin, target)
        else:
            sources = data.setdefault("sources", [])
            if str(origin.resolve()) not in sources:
                sources.append(str(origin.resolve()))


def add_area(name: str, description: str = "", template: str = "", docs: Optional[list[str]] = None,
             copy: bool = False) -> Layer:
    from .org_templates import area_template

    if not exists():
        raise ValueError("Crie a organização primeiro: hatcli org init \"Nome da empresa\"")
    key = slug(name)
    if not key:
        raise ValueError(f"Nome de área inválido: {name!r}")
    folder = org_dir() / "areas" / key
    if (folder / "area.yml").exists():
        raise ValueError(f"A área '{key}' já existe.")
    base = area_template(template or key) if (template or area_template(key)) else None
    if template and not base:
        from .org_templates import AREAS

        raise ValueError(f"Modelo de área desconhecido: {template} (disponíveis: {', '.join(sorted(AREAS))})")
    data: dict = {"description": description or (base or {}).get("description", ""),
                  "instructions": (base or {}).get("instructions", ""),
                  "rules": list((base or {}).get("rules", [])), "glossary": {}}
    _attach(folder, data, docs or [], copy)
    _write(folder / "area.yml", data)
    (folder / "docs").mkdir(parents=True, exist_ok=True)
    return find(f"{layers()[0].name}.{key}")  # type: ignore[return-value]


def add_topic(area: str, name: str, description: str = "", docs: Optional[list[str]] = None,
              copy: bool = False) -> Layer:
    from .org_templates import area_template

    if not exists():
        raise ValueError("Crie a organização primeiro: hatcli org init \"Nome da empresa\"")
    area_key, topic_key = slug(area), slug(name)
    folder = org_dir() / "areas" / area_key / "topics" / topic_key
    if not (org_dir() / "areas" / area_key / "area.yml").is_file():
        raise ValueError(f"A área '{area_key}' não existe. Crie com: hatcli org area add {area_key}")
    if not topic_key:
        raise ValueError(f"Nome de assunto inválido: {name!r}")
    if (folder / "topic.yml").exists():
        raise ValueError(f"O assunto '{area_key}/{topic_key}' já existe.")
    suggested = ((area_template(area_key) or {}).get("topics") or {}).get(topic_key, "")
    data: dict = {"description": description or suggested, "instructions": "",
                  "rules": [], "glossary": {}}
    _attach(folder, data, docs or [], copy)
    _write(folder / "topic.yml", data)
    (folder / "docs").mkdir(parents=True, exist_ok=True)
    return find(f"{layers()[0].name}.{area_key}.{topic_key}")  # type: ignore[return-value]


# ------------------------------------------------------------------ índices
class LayeredRAG:
    """Busca nas camadas de uma vez, da mais específica para a mais geral, intercalando os resultados."""

    def __init__(self, parts: list[tuple[str, LightRAG]]) -> None:
        self.parts = parts  # [(rótulo, índice)] do mais específico ao mais geral

    @property
    def chunks(self) -> list[DocumentChunk]:
        return [c for _, rag in self.parts for c in rag.chunks]

    def search(self, query: str, top_k: int = 5) -> list[DocumentChunk]:
        lists = [rag.search(query, top_k) for _, rag in self.parts]
        out: list[DocumentChunk] = []
        for rank in range(top_k):
            for hits in lists:
                if rank < len(hits) and hits[rank] not in out:
                    out.append(hits[rank])
        return out[:top_k]

    def get_context(self, query: str, top_k: int = 5, max_chars: int = 6000) -> str:
        label = {c.id: name for name, rag in self.parts for c in rag.chunks}
        base = org_dir().resolve()
        parts: list[str] = []
        total = 0
        for chunk in self.search(query, top_k):
            try:
                source = str(Path(chunk.source).resolve().relative_to(base))
            except ValueError:
                source = chunk.source
            piece = f"\n[Fonte: {source} · {label.get(chunk.id, '')}]\n{chunk.content}\n"
            room = max_chars - total
            if len(piece) > room:
                if parts:
                    break
                piece = piece[:room]
            parts.append(piece)
            total += len(piece)
        return "\n".join(parts)


def _index_file(name: str) -> Path:
    key = hashlib.sha1(str(org_dir().resolve()).encode()).hexdigest()[:10]
    return paths.home() / "org-index" / key / f"{name}.json"


_synced: set[tuple[str, str]] = set()
_loaded: dict[tuple[str, str], LightRAG] = {}


def _layer_index(layer: Layer, force: bool = False) -> tuple[LightRAG, dict]:
    """Índice da camada, posto em dia com as pastas (uma vez por execução, ou sempre com force)."""
    key = (str(org_dir()), layer.name)
    file = _index_file(layer.name)
    rag = _loaded.get(key)
    if rag is None:
        rag = LightRAG.load(file) if file.is_file() else LightRAG(layer.name)
        _loaded[key] = rag
    report: dict = {}
    if force or key not in _synced:
        report = rag.sync_folders(layer.roots())
        _synced.add(key)
        if any(report.get(k) for k in ("novos", "alterados", "removidos")) or not file.is_file():
            rag.save(file)
    return rag, report


def rag_for(name: str) -> Optional[LayeredRAG]:
    """Índice composto do especialista (None se nenhuma camada tiver documentos)."""
    if not exists():
        return None
    everything = layers()
    layer = next((item for item in everything if item.name == name), None)
    if not layer:
        return None
    parts = []
    for step in reversed(chain(layer, everything)):
        rag, _ = _layer_index(step)
        if rag.chunks:
            parts.append((step.title or step.name, rag))
    return LayeredRAG(parts) if parts else None


def index(name: str = "") -> list[tuple[str, dict, int]]:
    """Atualiza os índices. Sem nome, todas as camadas. Devolve (camada, relatório, trechos)."""
    out = []
    for layer in layers():
        if name and layer.name != name:
            continue
        rag, report = _layer_index(layer, force=True)
        out.append((layer.name, report, len(rag.chunks)))
    return out


# ------------------------------------------------------------------ rascunho com o modelo
DRAFT_PROMPT = """Você está configurando um assistente interno de empresa. Abaixo estão amostras dos documentos \
que ele vai consultar ({where}).

{samples}

Responda SOMENTE com um JSON (sem texto fora dele) com estas chaves:
- "description": uma frase dizendo para que serve o assistente;
- "instructions": 3 a 6 linhas de como ele deve trabalhar com esses documentos (tom, formato, cuidados);
- "rules": lista de 3 a 6 regras sobre COMO o assistente deve se comportar (cuidados, limites, o que nunca fazer); \
não copie o conteúdo dos documentos, que ele já consulta à parte;
- "glossary": objeto termo -> definição, só com termos próprios que aparecem nos documentos (até 12);
- "keywords": até 10 palavras-chave do assunto;
- "tests": lista de 3 a 5 objetos {{"pergunta": ..., "deve_conter": [trechos curtos que a resposta correta precisa ter]}}, \
com perguntas cuja resposta esteja nas amostras. Em "deve_conter" use trechos LITERAIS dos documentos (números, \
nomes, prazos), exatamente como estão escritos, e nunca palavras como "sim" ou "não".
Use apenas o que está nas amostras; não invente fatos."""


def _samples(layer: Layer, files: int = 10, chars: int = 1200) -> str:
    found: list[str] = []
    for root in layer.roots():
        if not root.is_dir():
            continue
        for file in sorted(root.rglob("*")):
            if len(found) >= files:
                break
            if not file.is_file() or file.suffix.lower() not in TEXT_SUFFIXES or any(
                    p.startswith(".") for p in file.relative_to(root).parts):
                continue
            try:
                text = " ".join(extract_text(file).split())[:chars]
            except Exception:
                continue
            if text:
                found.append(f"### {file.name}\n{text}")
    return "\n\n".join(found)


def draft(layer: Layer, ask: Callable[[str], str]) -> dict:
    """Pede ao modelo uma proposta de configuração a partir dos documentos. Não grava nada."""
    samples = _samples(layer)
    if not samples:
        raise ValueError("Não há documentos para analisar: passe --docs ou ponha arquivos em "
                         f"{layer.folder / 'docs'}")
    where = " / ".join(s.title for s in chain(layer))
    text = ask(DRAFT_PROMPT.format(where=where, samples=samples))
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError("O modelo não devolveu um JSON válido. Tente de novo ou use um modelo maior.")
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise ValueError(f"O modelo devolveu um JSON inválido: {exc}") from exc
    return data if isinstance(data, dict) else {}


def apply_draft(layer: Layer, proposal: dict, overwrite: bool = False) -> list[str]:
    """Grava a proposta SEM apagar o que a pessoa já escreveu (a menos que overwrite). Devolve o que mudou."""
    data = dict(layer.data)
    changed: list[str] = []
    for key in ("description", "instructions", "keywords"):
        value = proposal.get(key)
        if value and (overwrite or not data.get(key)):
            data[key] = value
            changed.append(key)
    rules = [str(r) for r in proposal.get("rules") or [] if isinstance(r, str)]
    if rules and (new := [r for r in rules if r not in (data.get("rules") or [])]):
        data["rules"] = [*(data.get("rules") or []), *new]
        changed.append("rules")
    glossary = {str(k): str(v) for k, v in (proposal.get("glossary") or {}).items()} if isinstance(
        proposal.get("glossary"), dict) else {}
    if glossary and (new := {k: v for k, v in glossary.items() if k not in (data.get("glossary") or {})}):
        data["glossary"] = {**(data.get("glossary") or {}), **new}
        changed.append("glossary")
    _write(layer.file, data)
    tests = [t for t in proposal.get("tests") or [] if isinstance(t, dict) and t.get("pergunta")]
    tests_file = layer.folder / "tests.yml"
    if tests and (overwrite or not tests_file.exists()):
        _write(tests_file, {"testes": [{"pergunta": str(t["pergunta"]),
                                        "deve_conter": [str(x) for x in t.get("deve_conter") or []]} for t in tests]})
        changed.append("tests.yml")
    return changed


# ------------------------------------------------------------------ testes
def _fold(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in folded if not unicodedata.combining(c))


def load_tests(layer: Layer) -> list[dict]:
    file = layer.folder / "tests.yml"
    if not file.is_file():
        return []
    cases = _read(file).get("testes") or []
    return [c for c in cases if isinstance(c, dict) and c.get("pergunta")]


def run_tests(layer: Layer, answer: Optional[Callable[[str], str]] = None) -> list[dict]:
    """Roda as perguntas de tests.yml. Sem `answer`, confere só a busca nos documentos (rápido, sem modelo)."""
    rag = rag_for(layer.name)
    results = []
    for case in load_tests(layer):
        question = str(case["pergunta"])
        text = answer(question) if answer else (rag.get_context(question) if rag else "")
        haystack = _fold(text)
        missing = [t for t in map(str, case.get("deve_conter") or []) if _fold(t) not in haystack]
        banned = [t for t in map(str, case.get("nao_deve_conter") or []) if _fold(t) in haystack]
        results.append({"pergunta": question, "ok": not missing and not banned, "faltou": missing, "proibido": banned})
    return results


# ------------------------------------------------------------------ escolha automática de área/assunto
ROUTE_MIN = 3.0      # pontuação mínima para assumir um assunto sem a pessoa pedir
ROUTE_MARGIN = 1.3   # e vantagem sobre o segundo colocado
_STOP = set("""a o as os um uma uns umas de do da dos das em no na nos nas por para com sem sobre entre ate que qual quais
quem como quando onde porque e ou mas se ja nao sim mais menos muito pouco ao aos ha tem ter ser esta este esse essa isso isto quanto quantos quantas preciso posso gostaria
meu minha seu sua nosso nossa voce eu me te lhe pode posso preciso quero gostaria favor fazer faca faz""".split())


def _words(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9]+", _fold(text)):
        if w in _STOP or len(w) < 3:
            continue
        for suffix in ("coes", "oes", "ais", "eis", "es", "s"):
            if w.endswith(suffix) and len(w) > len(suffix) + 3:
                w = w[: -len(suffix)]
                break
        out.append(w[:6])  # radical, para "conciliar" casar com "conciliação"
    return out


def _profile_of(layer: Layer) -> dict[str, float]:
    """Palavras que identificam a camada (título e palavras-chave pesam mais que a descrição)."""
    weights: dict[str, float] = {}

    def add(text: str, weight: float) -> None:
        for w in _words(text):
            weights[w] = max(weights.get(w, 0.0), weight)

    add(layer.title.replace("-", " "), 3.0)
    for key in layer.data.get("keywords") or []:
        add(str(key), 2.5)
    add(str(layer.data.get("description") or ""), 1.5)
    for term in (layer.data.get("glossary") or {}):
        add(str(term), 1.5)
    return weights


def route(text: str) -> Optional[Layer]:
    """Escolhe a área ou o assunto da empresa que combina com a pergunta, ou None se não tiver certeza.

    Usa o que a pessoa configurou (título, palavras-chave, descrição, glossário) e os próprios documentos da camada.
    Só considera assuntos e áreas, e prefere o mais específico em caso de empate.
    """
    if not exists() or len(text.split()) < 4 or text.lstrip().startswith("/"):
        return None
    try:
        everything = layers()
    except ValueError:
        return None
    candidates = [item for item in everything if item.kind != "org"]
    query = set(_words(text))
    if not candidates or not query:
        return None
    profiles = {item.name: _profile_of(item) for item in candidates}
    df: dict[str, int] = {}
    for profile in profiles.values():
        for w in profile:
            df[w] = df.get(w, 0) + 1
    n = len(candidates)
    scored: list[tuple[float, Layer]] = []
    for item in candidates:
        meta = sum(weight * (1.0 + (1.0 / df[w] if n > 1 else 0.0)) for w, weight in profiles[item.name].items() if w in query)
        hits, total = 0, 0
        file = _index_file(item.name)
        if (rag := _loaded.get((str(org_dir()), item.name))) or file.is_file():
            rag = rag or LightRAG.load(file)
            hits, total = rag.coverage(text)
        content = 5.0 * hits / total if hits >= 2 and total and hits / total >= 0.4 else 0.0
        scored.append((meta + content, item))
    scored.sort(key=lambda pair: (-pair[0], pair[1].kind != "topic"))
    if scored[0][0] < ROUTE_MIN:
        return None
    if len(scored) > 1 and scored[0][0] < scored[1][0] * ROUTE_MARGIN:
        return None
    return scored[0][1]
