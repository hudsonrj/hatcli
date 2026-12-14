"""Agentes criados pelo usuário: arquivos .md em ~/.hatcli/agents (e .hatcli/agents em pastas confiáveis).

    ---
    description: Revisa SQL
    mode: plan          # opcional: plan | edits | auto (padrão: o modo da sessão)
    ---
    Você é um DBA sênior...   <- o corpo é o prompt do agente
"""

from __future__ import annotations

import re
from pathlib import Path

from .. import paths
from ..agent_skills import NAME, _split
from .registry import agent_registry

MODES = ("plan", "edits", "auto")


def folders() -> list[Path]:
    found = [paths.home() / "agents"]
    if paths.is_trusted():
        found.append(Path.cwd() / ".hatcli" / "agents")
    return found


def create(name: str, description: str, prompt: str, mode: str = "") -> Path:
    if not NAME.fullmatch(name):
        raise ValueError("nome inválido: use letras minúsculas, números e hífens")
    if mode and mode not in MODES:
        raise ValueError(f"modo inválido: {mode} (use {', '.join(MODES)})")
    file = paths.home() / "agents" / f"{name}.md"
    if file.exists() or agent_registry.get(name):
        raise ValueError(f"já existe um agente chamado '{name}'")
    file.parent.mkdir(parents=True, exist_ok=True)
    description = " ".join(description.split()).replace('"', "'")
    head = f'description: "{description}"\n' + (f"mode: {mode}\n" if mode else "")
    file.write_text(f"---\n{head}---\n{prompt.strip()}\n", encoding="utf-8")
    load()
    return file


def delete(name: str) -> bool:
    file = paths.home() / "agents" / f"{name}.md"
    if NAME.fullmatch(name) and file.is_file():
        file.unlink()
        agent_registry._agents.pop(name, None)
        return True
    return False


def load() -> int:
    count = 0
    for folder in folders():
        for file in sorted(folder.glob("*.md")):
            meta, body = _split(file.read_text(encoding="utf-8", errors="replace"))
            if not NAME.fullmatch(file.stem) or not body.strip():
                continue
            if agent_registry.get(file.stem) and not getattr(agent_registry.get(file.stem), "custom", False):
                continue  # nunca substitui um agente nativo
            agent_registry.register(file.stem, str(meta.get("description", "")), body.strip())
            agent = agent_registry.get(file.stem)
            agent.custom = True
            agent.mode = str(meta["mode"]) if str(meta.get("mode", "")) in MODES else ""
            count += 1
    return count
