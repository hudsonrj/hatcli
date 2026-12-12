"""Gerência de sessões de conversa da hatcli.

Salva o histórico de mensagens em arquivos JSON dentro de .hatcli/sessions/,
permitindo retomar uma conversa exatamente de onde parou.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from .provider import LLMMessage

SESSIONS_DIR = Path(os.getenv("HATCLI_SESSIONS_DIR", ".hatcli/sessions"))
SESSIONS_DIR.mkdir(parents=True, exist_ok=True)


def _session_path(name: str) -> Path:
    return SESSIONS_DIR / f"{name}.json"


def list_sessions() -> list[str]:
    if not SESSIONS_DIR.exists():
        return []
    return sorted(p.stem for p in SESSIONS_DIR.glob("*.json"))


def save_session(name: str, messages: list[LLMMessage]) -> None:
    payload = [
        {
            "role": m.role,
            "content": m.content,
            "tool_calls": m.tool_calls,
            "tool_call_id": m.tool_call_id,
        }
        for m in messages
    ]
    _session_path(name).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_session(name: str) -> list[LLMMessage]:
    p = _session_path(name)
    if not p.exists():
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    return [
        LLMMessage(
            role=item["role"],
            content=item.get("content", ""),
            tool_calls=item.get("tool_calls", []),
            tool_call_id=item.get("tool_call_id"),
        )
        for item in data
    ]


def delete_session(name: str) -> bool:
    p = _session_path(name)
    if p.exists():
        p.unlink()
        return True
    return False
