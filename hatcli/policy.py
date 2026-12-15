"""Política de permissões: o que a hatcli pode fazer nesta máquina.

Cinco capacidades, cada uma `on` (segue o modo de execução), `ask` (sempre pergunta, até no modo auto) ou `off` (bloqueada: o
modelo nem enxerga a ferramenta):

    terminal         rodar comandos (run_shell)
    escrita          criar e alterar arquivos (write_file, edit_file, save_report)
    internet         ler páginas e pesquisar (web_fetch, web_search)
    leitura-externa  ler arquivos fora do projeto e segredos como .env (só `ask` ou `off`)
    skills           skills em Python (as instruções SKILL.md não executam nada e sempre valem)

Mais: pastas onde a escrita é permitida, comandos extras bloqueados e domínios da internet.

Quem manda: o arquivo do ADMINISTRADOR (HATCLI_POLICY, /etc/hatcli/policy.yml ou policy.yml na pasta da organização, que vai no git da
empresa) e o do USUÁRIO (~/.hatcli/policy.yml, mexido por /permissoes). Vale o mais restritivo dos dois: o usuário aperta, nunca solta
o que o administrador travou.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import paths
from .config import setting

CAPS = ("terminal", "escrita", "internet", "leitura-externa", "skills")
STATES = ("on", "ask", "off")
RANK = {"on": 0, "ask": 1, "off": 2}
LABEL = {
    "terminal": "rodar comandos no terminal",
    "escrita": "criar e alterar arquivos",
    "internet": "acessar a internet (ler páginas e pesquisar)",
    "leitura-externa": "ler arquivos fora do projeto e segredos (.env, chaves)",
    "skills": "executar skills em Python",
}
TOOL_CAP = {"run_shell": "terminal", "write_file": "escrita", "edit_file": "escrita", "save_report": "escrita",
            "web_fetch": "internet", "web_search": "internet"}
NETWORK_TOOLS = {"web_fetch", "web_search"}

PRESETS: dict[str, dict] = {
    "padrao": {"terminal": "on", "escrita": "on", "internet": "on", "leitura-externa": "ask", "skills": "on"},
    "escritorio": {"terminal": "off", "escrita": "ask", "internet": "on", "leitura-externa": "ask", "skills": "off"},
    "leitura": {"terminal": "off", "escrita": "off", "internet": "on", "leitura-externa": "ask", "skills": "off"},
    "offline": {"terminal": "off", "escrita": "off", "internet": "off", "leitura-externa": "off", "skills": "off"},
}
PRESET_HELP = {
    "padrao": "tudo liberado, seguindo o modo de execução (o comportamento de sempre)",
    "escritorio": "sem terminal; só grava arquivos com a sua confirmação; internet liberada",
    "leitura": "só lê e pesquisa: não roda comandos nem altera nada",
    "offline": "só lê arquivos do projeto: sem terminal, sem gravar, sem internet",
}


def tool_cap(name: str) -> str | None:
    if name.startswith("skill_"):
        return "skills"
    return TOOL_CAP.get(name)


@dataclass
class Effective:
    states: dict[str, str] = field(default_factory=lambda: {c: "on" for c in CAPS} | {"leitura-externa": "ask"})
    locked: dict[str, str] = field(default_factory=dict)  # capacidade -> de onde veio a trava
    explicit: set[str] = field(default_factory=set)  # capacidades que alguém definiu em arquivo (não é o padrão)
    write_paths: list[Path] | None = None
    deny_commands: list[re.Pattern] = field(default_factory=list)
    web_allow: list[str] = field(default_factory=list)
    web_deny: list[str] = field(default_factory=list)


def user_file() -> Path:
    return paths.home() / "policy.yml"


def admin_files() -> list[Path]:
    from . import org

    found = []
    if env := setting("HATCLI_POLICY"):
        found.append(Path(env).expanduser())
    found.append(Path("/etc/hatcli/policy.yml"))
    if org.exists():
        found.append(org.org_dir() / "policy.yml")
    return found


def _read(file: Path) -> dict:
    try:
        data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}
    return data if isinstance(data, dict) else {}


def _state(value) -> str | None:
    text = str(value).strip().lower() if value is not None else ""
    text = {"true": "on", "sim": "on", "liberado": "on", "pergunta": "ask", "perguntar": "ask", "false": "off",
            "nao": "off", "não": "off", "bloqueado": "off", "desligado": "off", "ligado": "on"}.get(text, text)
    return text if text in STATES else None


def _list(value) -> list[str]:
    return [str(x).strip() for x in value] if isinstance(value, list) else []


_cache: tuple[tuple, Effective] | None = None


def _signature() -> tuple:
    files = [*admin_files(), user_file()]
    return (tuple((str(f), f.stat().st_mtime_ns if f.is_file() else 0) for f in files),
            setting("HATCLI_WEB"), setting("HATCLI_WEB_ALLOW"), setting("HATCLI_WEB_DENY"), str(Path.cwd()))


def load() -> Effective:
    """Junta administrador e usuário; vale o mais restritivo."""
    global _cache
    sig = _signature()
    if _cache and _cache[0] == sig:
        return _cache[1]
    eff = Effective()
    sources = [(f, True) for f in admin_files() if f.is_file()] + ([(user_file(), False)] if user_file().is_file() else [])
    write_lists: list[list[Path]] = []
    admin_write: list[Path] | None = None
    admin_allow: list[str] | None = None
    for file, is_admin in sources:
        data = _read(file)
        for cap in CAPS:
            state = _state(data.get(cap))
            if cap == "leitura-externa" and state == "on":
                state = "ask"
            if state:
                eff.explicit.add(cap)
            if state and RANK[state] > RANK[eff.states[cap]]:
                eff.states[cap] = state
                if is_admin:
                    eff.locked[cap] = str(file)
            elif state and is_admin and RANK[state] == RANK[eff.states[cap]]:
                eff.locked.setdefault(cap, str(file))
        folders = _list(data.get("pastas-de-escrita"))
        if folders:
            resolved = [Path(f).expanduser().resolve() if Path(f).expanduser().is_absolute() else (Path.cwd() / f).resolve()
                        for f in folders]
            if is_admin:
                admin_write = (admin_write or []) + resolved
            else:
                write_lists.append(resolved)
        for pattern in _list(data.get("comandos-bloqueados")):
            try:
                eff.deny_commands.append(re.compile(pattern, re.IGNORECASE))
            except re.error:
                continue
        eff.web_deny += [d.lower().lstrip(".") for d in _list(data.get("internet-bloquear"))]
        if allow := [d.lower().lstrip(".") for d in _list(data.get("internet-permitir"))]:
            if is_admin:
                admin_allow = (admin_allow or []) + allow
            elif admin_allow is None:
                eff.web_allow = allow
    eff.write_paths = admin_write if admin_write is not None else (write_lists[0] if write_lists else None)
    if admin_allow is not None:
        eff.web_allow = admin_allow
    if (setting("HATCLI_WEB") or "1").strip().lower() in ("0", "false", "off", "no", "nao"):
        eff.states["internet"] = "off"
        eff.locked.setdefault("internet", "HATCLI_WEB=0")
    _cache = (sig, eff)
    return eff


def state(cap: str) -> str:
    return load().states.get(cap, "on")


def write_allowed(path: str) -> bool:
    folders = load().write_paths
    if folders is None:
        return True
    target = Path(path).expanduser()
    target = (target if target.is_absolute() else Path.cwd() / target).resolve()
    return any(target == f or f in target.parents for f in folders)


def command_blocked(command: str) -> str | None:
    for pattern in load().deny_commands:
        if pattern.search(command):
            return pattern.pattern
    return None


# ------------------------------------------------------------------ edição (arquivo do usuário)
def _write_user(data: dict) -> Path:
    file = user_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return file


def read_user() -> dict:
    return _read(user_file()) if user_file().is_file() else {}


def set_state(cap: str, value: str) -> str:
    """Muda uma capacidade no arquivo do usuário. Devolve um aviso se uma trava do administrador prevalece."""
    cap = {"shell": "terminal", "comandos": "terminal", "write": "escrita", "gravar": "escrita", "alterar": "escrita",
           "web": "internet", "leitura": "leitura-externa", "externa": "leitura-externa"}.get(cap.lower(), cap.lower())
    if cap not in CAPS:
        raise ValueError(f"Capacidade desconhecida: {cap}. Opções: {', '.join(CAPS)}")
    new = _state(value)
    if not new:
        raise ValueError("Use on, ask ou off (ligado, perguntar, desligado).")
    if cap == "leitura-externa" and new == "on":
        new = "ask"
    data = read_user()
    data[cap] = new
    _write_user(data)
    lock = load().locked.get(cap)
    if lock and RANK[load().states[cap]] > RANK[new]:
        return f"O administrador travou '{cap}' em {load().states[cap]} ({lock}); a sua escolha não afrouxa isso."
    return ""


def apply_preset(name: str) -> None:
    if name not in PRESETS:
        raise ValueError(f"Predefinição desconhecida: {name}. Opções: {', '.join(PRESETS)}")
    data = {k: v for k, v in read_user().items() if k not in CAPS}  # mantém pastas, comandos e domínios
    _write_user({**PRESETS[name], **data})


def reset() -> None:
    user_file().unlink(missing_ok=True)


def restrictions() -> list[str]:
    """Frases sobre o que está bloqueado, para o modelo saber e explicar em vez de insistir."""
    eff = load()
    out = []
    for cap in CAPS:
        if eff.states[cap] == "off":
            out.append(f"não é permitido {LABEL[cap]} (bloqueado pela política)")
    if eff.write_paths is not None:
        out.append("arquivos só podem ser gravados em: " + ", ".join(str(p) for p in eff.write_paths))
    return out


def table() -> str:
    eff = load()
    icon = {"on": "✅ livre", "ask": "❓ pergunta", "off": "⛔ bloqueado"}
    rows = ["| Capacidade | Estado | Origem |", "|---|---|---|"]
    for cap in CAPS:
        origin = f"🔒 {eff.locked[cap]}" if cap in eff.locked else ("você" if cap in read_user() else "padrão")
        rows.append(f"| {cap}: {LABEL[cap]} | {icon[eff.states[cap]]} | {origin} |")
    extra = []
    if eff.write_paths is not None:
        extra.append("Escrita só em: " + ", ".join(str(p) for p in eff.write_paths))
    if eff.deny_commands:
        extra.append(f"{len(eff.deny_commands)} padrão(ões) de comando bloqueado(s)")
    if eff.web_allow:
        extra.append("Internet só nestes domínios: " + ", ".join(eff.web_allow))
    if eff.web_deny:
        extra.append("Internet bloqueada para: " + ", ".join(eff.web_deny))
    help_ = ("\n\nMude com `/permissoes <capacidade> on|ask|off` (ex.: `/permissoes terminal off`) ou escolha uma predefinição: "
             + "; ".join(f"`/permissoes predefinicao {k}` ({v})" for k, v in PRESET_HELP.items()) + ".")
    return "\n".join(rows) + ("\n\n" + "\n".join(f"- {e}" for e in extra) if extra else "") + help_
