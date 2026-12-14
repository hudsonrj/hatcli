"""Sessões em ~/.hatcli/sessions/: mensagens, plano e pontos de restauração."""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict
from datetime import datetime

from . import paths
from .provider import LLMMessage


def clean_name(name: str) -> str:
    cleaned = re.sub(r"[^\w.-]+", "-", name.strip()).strip(".-")
    if not cleaned:
        raise ValueError(f"Nome de sessão inválido: {name!r}")
    return cleaned[:80]


def new_name() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S-%f")[:-3]


def _path(name: str):
    return paths.sessions_dir() / f"{clean_name(name)}.json"


def list_sessions() -> list[str]:
    """Mais recentes primeiro."""
    folder = paths.sessions_dir()
    if not folder.is_dir():
        return []
    files = sorted(folder.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [p.stem for p in files]


def load_data(name: str) -> dict:
    """{meta, messages, todos, checkpoints}; aceita o formato antigo (lista)."""
    try:
        data = json.loads(_path(name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if isinstance(data, list):
        return {"meta": {}, "messages": data}
    return data if isinstance(data, dict) else {}


def session_title(name: str) -> str:
    data = load_data(name)
    if title := data.get("meta", {}).get("title"):
        return title
    for item in data.get("messages", []):
        if item.get("role") == "user":
            return " ".join(str(item.get("content", "")).split())[:60]
    return ""


def ago(timestamp: float) -> str:
    secs = max(0, int(datetime.now().timestamp() - timestamp))
    for size, unit in ((86400 * 30, "mês"), (86400 * 7, "sem"), (86400, "d"), (3600, "h"), (60, "min")):
        if secs >= size:
            n = secs // size
            return f"{n} {'meses' if unit == 'mês' and n > 1 else unit} atrás"
    return "agora há pouco"


def session_info(name: str) -> dict:
    """Resumo para listas: título, pasta, nº de mensagens do usuário e quando mudou."""
    data = load_data(name)
    try:
        mtime = _path(name).stat().st_mtime
    except OSError:
        mtime = 0.0
    users = sum(1 for m in data.get("messages", []) if m.get("role") == "user")
    return {"name": name, "title": session_title(name) or "(sem título)",
            "cwd": data.get("meta", {}).get("cwd", ""), "turns": users, "mtime": mtime, "ago": ago(mtime)}


def list_infos(folder: str | None = None) -> list[dict]:
    """Conversas com conteúdo, mais recentes primeiro; folder filtra pela pasta."""
    infos = [session_info(n) for n in list_sessions()]
    infos = [i for i in infos if i["turns"]]
    return [i for i in infos if i["cwd"] == folder] if folder else infos


def find_session(query: str, folder: str | None = None) -> str:
    """Nome exato, número da lista, prefixo, trecho do título ('last' = a mais recente)."""
    q = query.strip().lower()
    folder = folder or os.getcwd()
    here = list_infos(folder)
    everywhere = list_infos()
    if q in ("last", "ultima", "última", "recente"):
        return (here or everywhere or [{"name": ""}])[0]["name"]
    if q.isdigit() and 1 <= int(q) <= len(here):
        return here[int(q) - 1]["name"]
    for pool in (here, everywhere):
        for i in pool:
            if i["name"].lower() == q:
                return i["name"]
        for i in pool:
            if i["name"].lower().startswith(q) or q in i["title"].lower():
                return i["name"]
    return ""


def latest_session(folder: str | None = None) -> str:
    """A conversa mais recente desta pasta."""
    folder = folder or os.getcwd()
    for name in list_sessions():
        if load_data(name).get("meta", {}).get("cwd") == folder:
            return name
    return ""


def save_session(name: str, messages: list[LLMMessage], todos: list | None = None,
                 checkpoints: list | None = None, title: str = "") -> None:
    file = _path(name)
    file.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "meta": {"cwd": os.getcwd(), "title": title},
        "messages": [asdict(m) for m in messages],
        "todos": todos or [],
        "checkpoints": checkpoints or [],
    }
    tmp = file.with_suffix(".tmp")
    # pode conter trechos de arquivos do projeto: só o dono lê
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    tmp.replace(file)


def load_session(name: str) -> list[LLMMessage]:
    try:
        return [
            LLMMessage(
                role=item["role"],
                content=item.get("content") or "",
                tool_calls=item.get("tool_calls") or [],
                tool_call_id=item.get("tool_call_id"),
                name=item.get("name"),
            )
            for item in load_data(name).get("messages", [])
        ]
    except (KeyError, TypeError, AttributeError):
        return []


def delete_session(name: str) -> bool:
    file = _path(name)
    if file.exists():
        file.unlink()
        return True
    return False
