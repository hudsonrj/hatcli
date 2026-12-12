"""Sistema de plugins dinamicos para hatcli.

Carrega skills e agentes a partir de pastas externas (ex: skills_custom/,
agents_custom/), permitindo estender a hatcli sem modificar o pacote principal.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Optional

from .skills.registry import skill_registry
from .agents.registry import agent_registry


def load_skills_from_folder(folder: str | Path) -> int:
    """Carrega todas as skills de arquivos .py em uma pasta.

    Cada arquivo deve registrar suas skills chamando skill_registry.register().
    Retorna a quantidade de arquivos carregados com sucesso.
    """
    folder_path = Path(folder)
    if not folder_path.exists():
        return 0

    count = 0
    for py_file in sorted(folder_path.glob("*.py")):
        if py_file.name.startswith("_"):
            continue
        try:
            _load_module(py_file)
            count += 1
        except Exception as exc:  # pragma: no cover
            print(f"[hatcli] Aviso: falha ao carregar skill '{py_file.name}': {exc}")
    return count


def load_agents_from_folder(folder: str | Path) -> int:
    """Carrega todos os agentes de arquivos .py em uma pasta.

    Retorna a quantidade de arquivos carregados com sucesso.
    """
    folder_path = Path(folder)
    if not folder_path.exists():
        return 0

    count = 0
    for py_file in sorted(folder_path.glob("*.py")):
        if py_file.name.startswith("_"):
            continue
        try:
            _load_module(py_file)
            count += 1
        except Exception as exc:  # pragma: no cover
            print(f"[hatcli] Aviso: falha ao carregar agente '{py_file.name}': {exc}")
    return count


def _load_module(py_file: Path) -> Optional[ModuleType]:
    module_name = f"hatcli_plugin_{py_file.stem}_{abs(hash(str(py_file)))}"
    spec = importlib.util.spec_from_file_location(module_name, py_file)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module
