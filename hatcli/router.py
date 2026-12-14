"""Escolha automática do agente especialista para um pedido (léxica: sem chamada extra ao modelo).

Compara o pedido com nome e descrição de cada agente (TF-IDF simples). Como as descrições do pacote ECC
estão em inglês, termos comuns em português são traduzidos antes. Só escolhe com confiança: na dúvida, não
escolhe ninguém e a conversa segue normal.
"""

from __future__ import annotations

import math
import re
import unicodedata

from .agents.registry import agent_registry

MIN_SCORE = 4.0        # pontuação mínima do melhor candidato
MIN_MARGIN = 1.12      # o melhor precisa ser 15% melhor que o segundo

STOP = set("""a o os as um uma uns umas de do da dos das em no na nos nas por para com sem sobre ao aos que e ou mas se
meu minha meus minhas seu sua este esta isto esse essa isso aquele ele ela eles elas eu voce vc nos ser estar ter fazer faca
faz pode podia pode quero preciso gostaria favor please me te lhe mais menos muito muita pouco como qual quais quando onde
the and for with from this that these those you your please can could would should want need make just also into over
about what which who how why when where are was were been being have has had not but all any some each""".split())

GENERIC = set("""arquivo arquivos file files projeto project funcao function script app
feature recurso novo nova new criar crie create escrever escreva write usar use fazer implementar implement""".split())

# prefixo em português -> termos em inglês (as descrições dos agentes estão em inglês)
PT_EN = {
    "acessib": ["accessibility", "a11y", "wcag"], "seguran": ["security"], "injec": ["injection", "security!", "vulnerability"], "xss": ["xss", "security!"], "csrf": ["csrf", "security!"], "vulnerab": ["vulnerability", "security"],
    "teste": ["test", "testing"], "testar": ["test", "testing"], "tdd": ["tdd", "test"], "cobertura": ["coverage", "test"],
    "revis": ["review"], "revisa": ["review"], "bug": ["bug", "error"], "erro": ["error"], "falha": ["failure", "error"],
    "banco": ["database"], "sql": ["sql", "database"], "postgres": ["postgresql", "database"],
    "consulta": ["query"], "esquema": ["schema"], "migra": ["migration"],
    "arquitet": ["architecture", "architect"], "escalab": ["scalability"], "design": ["design"],
    "desempenho": ["performance"], "lent": ["performance"], "otimiz": ["optimization", "performance"],
    "rapid": ["performance"], "gargalo": ["performance", "bottleneck"],
    "rede": ["network"], "roteador": ["router", "network"], "switch": ["switch", "network"], "dns": ["dns", "network"],
    "documenta": ["documentation", "docs", "doc"], "comentario": ["comment"],
    "compila": ["build", "compilation"], "build": ["build"], "dependenc": ["dependency"],
    "refator": ["refactor"], "limpar": ["cleanup", "cleaner"], "limpeza": ["cleanup", "cleaner"], "codigo morto": ["dead"],
    "morto": ["dead", "cleanup"], "simplific": ["simplify", "simplifies", "simplifier"], "legivel": ["readable", "clarity"],
    "commit": ["commit", "commits"], "planej": ["planning", "planner", "plan"], "plano": ["plan", "planner"],
    "tipos": ["type"], "silenc": ["silent", "failures"], "engol": ["swallowed", "silent"],
    "marketing": ["marketing"], "campanha": ["campaign", "marketing"], "seo": ["seo"], "busca": ["search"],
    "pipeline": ["pipeline"], "aprendizado": ["learning"], "treinamento": ["training"], "modelo": ["model"],
    "aplicativo": ["app"], "movel": ["mobile"], "ponta a ponta": ["end-to-end", "e2e"], "e2e": ["e2e", "end-to-end"],
    "especifica": ["spec", "specification"], "codigo aberto": ["open-source"], "opensource": ["open-source"],
    "saude": ["healthcare"], "clinic": ["clinical", "healthcare"], "email": ["email"], "agenda": ["calendar"],
    "explor": ["explorer", "analyzes"], "entender": ["analyzes", "explorer"], "rastre": ["tracing", "trace"],
    "diagnost": ["diagnoses", "troubleshooter"], "atualiz": ["update", "updater"],
    "audit": ["review", "audit"], "codigo": ["code"],
}
# nomes de linguagens/frameworks: sozinhos não indicam o que o usuário quer (perguntar sobre Python não é pedir revisão)
LANG = set("""python go rust java kotlin swift react vue django fastapi flutter dart typescript javascript php ruby cpp
csharp fsharp gdscript bengali harmonyos pytorch dotnet kubernetes android code""".split())
ALIASES = {"c++": "cpp", "c#": "csharp", "f#": "fsharp", ".net": "dotnet", "node": "typescript", "js": "javascript",
           "golang": "go", "rails": "ruby", "springboot": "java", "k8s": "kubernetes"}


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def _stem(word: str) -> str:
    for suffix in ("ers", "er", "ing", "ions", "ion", "ed", "es", "s"):
        if len(word) > len(suffix) + 3 and word.endswith(suffix):
            word = word[: -len(suffix)]
            break
    return word[:-1] if len(word) > 4 and word.endswith("e") else word


def _words(text: str) -> list[str]:
    text = _norm(text)
    for raw, alias in ALIASES.items():
        text = text.replace(raw, f" {alias} ") if raw in ("c++", "c#", "f#", ".net") else text
    return [w for w in re.findall(r"[a-z0-9]+", text) if len(w) > 1]


def _terms(text: str) -> dict[str, int]:
    """termo -> quantas palavras do pedido levaram a ele (lento + desempenho reforçam 'performance')."""
    normalized = _norm(text)
    found: dict[str, int] = {}

    def add(terms) -> None:
        strong = {t.rstrip("!") for t in terms if t.endswith("!")}   # "termo!" = sinal forte (conta em dobro)
        for term in {_stem(t.rstrip("!")) for t in terms}:
            found[term] = found.get(term, 0) + (2 if term in {_stem(x) for x in strong} else 1)

    for prefix, english in PT_EN.items():
        if " " in prefix and prefix in normalized:
            add(english)
    for word in _words(text):
        word = ALIASES.get(word, word)
        if word in STOP:
            continue
        own = [word]  # cada palavra conta uma vez por termo, mesmo que a tradução repita o termo
        for prefix, english in PT_EN.items():
            if " " not in prefix and word.startswith(prefix):
                own += english
        add(own)
    drop = {_stem(g) for g in GENERIC} | {_stem(s) for s in STOP}
    return {t: c for t, c in found.items() if t not in drop}


class _Doc:
    def __init__(self, agent) -> None:
        self.agent = agent
        self.name = {_stem(w) for w in re.findall(r"[a-z0-9]+", _norm(agent.name))}
        self.desc = {_stem(w) for w in _words(agent.description or "") if len(w) > 2} - {_stem(s) for s in STOP}


def _candidates() -> list[_Doc]:
    return [_Doc(a) for a in agent_registry.list() if a.fn is None and a.name != "geral"]


def rank(text: str, limit: int = 3) -> list[tuple[float, str]]:
    docs = _candidates()
    query = _terms(text)
    if not query or not docs:
        return []
    n = len(docs)
    df = {q: sum(1 for d in docs if q in d.name or q in d.desc) for q in query}
    scored = []
    for d in docs:
        score = 0.0
        for q in query:
            if df[q] == 0:
                continue
            idf = math.log(1 + n / df[q])
            score += idf * (2.0 if q in d.name else 1.0 if q in d.desc else 0.0) * min(query[q], 4) ** 0.8
        if score:
            hit = (d.name | d.desc) & set(query)
            if not hit - {_stem(w) for w in LANG}:
                continue  # só a linguagem casou: não revela a intenção
            coverage = len(d.name & set(query)) / max(len(d.name - {_stem("specialist")}) or 1, 1)
            scored.append((score * (0.5 + 0.5 * min(coverage, 1.0)), d.agent.name))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return scored[:limit]


def pick(text: str):
    """O agente escolhido para o pedido, ou None (conversa curta, genérica ou ambígua)."""
    if len(_words(text)) < 3 or text.strip().startswith("/"):
        return None
    ranked = rank(text, 2)
    if not ranked:
        return None
    top = ranked[0][0]
    second = ranked[1][0] if len(ranked) > 1 else 0.0
    if top < MIN_SCORE or top < second * MIN_MARGIN:
        return None
    return agent_registry.get(ranked[0][1])
