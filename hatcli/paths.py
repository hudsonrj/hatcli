"""Locais de arquivos da hatcli.

A hatcli é instalada globalmente e usada em qualquer pasta, por isso os dados
do usuário ficam em ~/.hatcli (ou $HATCLI_HOME). Arquivos do projeto atual
(.env, skills_custom/, agents_custom/) só são lidos em pastas confiáveis,
porque podem executar código ou redirecionar a sua chave de API.
"""

from __future__ import annotations

import os
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
BUNDLED_MODELS = PACKAGE_DIR / "data" / "models"
BUNDLED_RECIPES = PACKAGE_DIR / "data" / "receitas"  # receitas de trabalho para gestores, analistas e gerentes
BUNDLED_SCRIPTS = PACKAGE_DIR / "data" / "scripts"
BUNDLED_ECC = PACKAGE_DIR / "data" / "ecc"  # agentes e skills do Everything Claude Code (MIT)


def home() -> Path:
    return Path(os.getenv("HATCLI_HOME") or Path.home() / ".hatcli")


def env_file() -> Path:
    return home() / ".env"


def sessions_dir() -> Path:
    return Path(os.getenv("HATCLI_SESSIONS_DIR") or home() / "sessions")


def models_dir() -> Path:
    return home() / "models"


def trust_file() -> Path:
    return home() / "trusted"


def _trusted() -> list[str]:
    try:
        return trust_file().read_text(encoding="utf-8").splitlines()
    except OSError:
        return []


def is_trusted(folder: Path | None = None) -> bool:
    folder = (folder or Path.cwd()).resolve()
    # o próprio repositório da hatcli (instalação em modo de desenvolvimento)
    return folder == PACKAGE_DIR.parent or str(folder) in _trusted()


def trust(folder: Path | None = None) -> Path:
    folder = (folder or Path.cwd()).resolve()
    if str(folder) not in _trusted():
        home().mkdir(parents=True, exist_ok=True)
        with trust_file().open("a", encoding="utf-8") as fh:
            fh.write(f"{folder}\n")
    return folder
