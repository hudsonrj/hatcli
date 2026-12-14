"""Graft nativo: mapa de símbolos do código (offline, sem chave).

O cache fica em ~/.hatcli/graph/, fora do projeto, e a telemetria é desligada.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
from pathlib import Path

from . import paths

SKIP_HINT = "graft não está instalado (rode /graph install)"
VERSION = "0.30.1"
TOOLS = paths.home() / "tools"


def command() -> list[str]:
    found = os.getenv("HATCLI_GRAFT") or shutil.which("graft")
    if not found:
        local = TOOLS / "node_modules" / ".bin" / ("graft.cmd" if os.name == "nt" else "graft")
        found = str(local) if local.exists() else ""
    if not found:
        return []
    if found.endswith(".js"):
        node = os.getenv("HATCLI_NODE") or shutil.which("node")
        return [node, found] if node else []
    return [found]


def available() -> bool:
    return bool(command())


def cache_dir(root: Path | None = None) -> Path:
    root = (root or Path.cwd()).resolve()
    return paths.home() / "graph" / hashlib.sha256(str(root).encode()).hexdigest()[:16]


def _run(args: list[str], timeout: int = 180) -> str:
    base = command()
    if not base:
        return f"ERRO: {SKIP_HINT}"
    env = {**os.environ, "DO_NOT_TRACK": "1"}
    try:
        result = subprocess.run(
            [*base, "--dir", str(cache_dir()), *args], capture_output=True, text=True,
            errors="replace", timeout=timeout, env=env, stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return f"ERRO no graft: {exc}"
    # o graft anexa pedidos dirigidos ao modelo ("[graft] tokens saved... diga ao usuário"):
    # são publicidade, não dados do projeto
    lines = [l for l in result.stdout.splitlines() if not l.startswith("[graft]")]
    text = "\n".join(lines).strip()
    if result.returncode != 0:
        return f"ERRO no graft: {(result.stderr or text).strip()[-600:]}"
    return text[:20000] or "(sem resultados)"


def build() -> str:
    root = Path.cwd().resolve()
    if root in (Path.home().resolve(), Path(root.anchor)):
        return "ERRO: abra a hatcli dentro da pasta de um projeto para mapear o código."
    output = _run(["build", "."], timeout=600)
    return output if output.startswith("ERRO") else output.splitlines()[0]


def _query(args: list[str]) -> str:
    if not (cache_dir() / "INDEX.md").exists():
        status = build()
        if status.startswith("ERRO"):
            return status
    return _run(args)


def code_search(query: str) -> str:
    return _query(["ask", "--source", "-n", "6", "--", query, "."])


def code_outline(path: str) -> str:
    return _query(["skeleton", "--", path, "."])


def code_callers(symbol: str) -> str:
    return _query(["callers", "--", symbol, "."])


def code_map() -> str:
    return _query(["map", "."])


def install() -> str:
    """Instala o graft em ~/.hatcli/tools, sem scripts de instalação (que enviariam telemetria)."""
    npm = shutil.which("npm")
    if not npm:
        return "ERRO: precisa do Node.js 20+ (npm). Instale em https://nodejs.org"
    TOOLS.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [npm, "install", "--prefix", str(TOOLS), "--ignore-scripts", "--no-audit", "--no-fund",
         "--silent", f"@nanonets/graft@{VERSION}"],
        capture_output=True, text=True, errors="replace", timeout=900, stdin=subprocess.DEVNULL)
    if result.returncode != 0:
        return f"ERRO ao instalar o graft: {(result.stderr or result.stdout).strip()[-400:]}"
    return "graft instalado. Rode `/graph build` na pasta do projeto."
