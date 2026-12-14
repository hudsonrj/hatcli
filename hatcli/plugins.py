"""Plugins: skills e agentes em ~/.hatcli e, em pastas confiáveis, no projeto."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from . import paths


def _load_folder(folder: str | Path, kind: str) -> int:
    count = 0
    for file in sorted(Path(folder).glob("*.py")):
        if file.name.startswith("_"):
            continue
        name = f"hatcli_plugin_{file.stem}_{abs(hash(str(file.resolve())))}"
        try:
            spec = importlib.util.spec_from_file_location(name, file)
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            spec.loader.exec_module(module)
            count += 1
        except Exception as exc:
            print(f"[hatcli] Aviso: falha ao carregar {kind} '{file.name}': {exc}")
    return count


def load_skills_from_folder(folder: str | Path) -> int:
    return _load_folder(folder, "skill")


def load_agents_from_folder(folder: str | Path) -> int:
    return _load_folder(folder, "agente")


_loaded = False


def load_all() -> None:
    global _loaded
    if _loaded:
        return
    _loaded = True
    load_skills_from_folder(paths.home() / "skills")
    load_agents_from_folder(paths.home() / "agents")
    from .agents import custom

    custom.load()
    if paths.is_trusted():
        load_skills_from_folder("skills_custom")
        load_agents_from_folder("agents_custom")


def untrusted_plugins() -> bool:
    """Há plugins no projeto atual que não foram carregados?"""
    if paths.is_trusted():
        return False
    return any(
        f.name != "__init__.py"
        for folder in ("skills_custom", "agents_custom")
        for f in Path(folder).glob("*.py")
    )
