from __future__ import annotations

import glob as globmod
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any


def run_shell(command: str, cwd: str | None = None) -> str:
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd or os.getcwd(),
            capture_output=True,
            text=True,
            timeout=120,
        )
        out = result.stdout or ""
        err = result.stderr or ""
        parts = []
        if out:
            parts.append(f"STDOUT:\n{out}")
        if err:
            parts.append(f"STDERR:\n{err}")
        parts.append(f"CODIGO DE SAIDA: {result.returncode}")
        return "\n".join(parts) if parts else "(sem saida)"
    except subprocess.TimeoutExpired:
        return "ERRO: comando excedeu o tempo limite de 120s"
    except Exception as exc:
        return f"ERRO ao executar comando: {exc}"


def read_file(path: str) -> str:
    try:
        p = Path(path)
        if not p.exists():
            return f"ERRO: arquivo nao encontrado: {path}"
        return p.read_text(encoding="utf-8")
    except Exception as exc:
        return f"ERRO ao ler {path}: {exc}"


def write_file(path: str, content: str) -> str:
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Arquivo escrito com sucesso: {path} ({len(content)} caracteres)"
    except Exception as exc:
        return f"ERRO ao escrever {path}: {exc}"


def list_files(pattern: str, cwd: str | None = None) -> str:
    try:
        base = cwd or os.getcwd()
        matches = globmod.glob(os.path.join(base, pattern), recursive=True)
        if not matches:
            return "(nenhum arquivo encontrado)"
        return "\n".join(sorted(matches))
    except Exception as exc:
        return f"ERRO ao listar arquivos: {exc}"


def grep_files(pattern: str, path: str = ".", include: str | None = None) -> str:
    try:
        results = []
        base = Path(path)
        for p in base.rglob("*"):
            if not p.is_file():
                continue
            if include and not p.match(include):
                continue
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            for i, line in enumerate(text.splitlines(), start=1):
                if re.search(pattern, line):
                    results.append(f"{p}:{i}: {line[:200]}")
        if not results:
            return "(nenhuma correspondencia encontrada)"
        return "\n".join(results[:100])
    except Exception as exc:
        return f"ERRO na busca: {exc}"


NATIVE_TOOLS: dict[str, dict[str, Any]] = {
    "run_shell": {
        "fn": run_shell,
        "name": "run_shell",
        "description": "Executa um comando de shell no terminal do sistema.",
        "parameters": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "Comando a executar"},
                "cwd": {"type": "string", "description": "Diretorio de trabalho (opcional)"},
            },
            "required": ["command"],
        },
    },
    "read_file": {
        "fn": read_file,
        "name": "read_file",
        "description": "Lê o conteúdo completo de um arquivo de texto.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Caminho do arquivo"},
            },
            "required": ["path"],
        },
    },
    "write_file": {
        "fn": write_file,
        "name": "write_file",
        "description": "Escreve conteúdo em um arquivo (cria o arquivo se não existir).",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Caminho do arquivo"},
                "content": {"type": "string", "description": "Conteúdo a escrever"},
            },
            "required": ["path", "content"],
        },
    },
    "list_files": {
        "fn": list_files,
        "name": "list_files",
        "description": "Lista arquivos correspondentes a um padrão glob.",
        "parameters": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Padrão glob, ex. '**/*.py'"},
                "cwd": {"type": "string", "description": "Diretório base (opcional)"},
            },
            "required": ["pattern"],
        },
    },
    "grep_files": {
        "fn": grep_files,
        "name": "grep_files",
        "description": "Busca por um padrão de texto em arquivos do projeto.",
        "parameters": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string", "description": "Padrão regex a buscar"},
                "path": {"type": "string", "description": "Diretório base (padrão '.')"},
                "include": {"type": "string", "description": "Filtro de arquivo, ex. '*.py'"},
            },
            "required": ["pattern"],
        },
    },
}

TOOL_DEFS = [
    {
        "name": v["name"],
        "description": v["description"],
        "parameters": v["parameters"],
    }
    for v in NATIVE_TOOLS.values()
]


def execute_tool(name: str, arguments: dict[str, Any]) -> str:
    entry = NATIVE_TOOLS.get(name)
    if not entry:
        return f"ERRO: tool desconhecida '{name}'"
    fn = entry["fn"]
    try:
        result = fn(**arguments)
        return result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, indent=2)
    except TypeError as exc:
        return f"ERRO de parametros na tool '{name}': {exc}"
    except Exception as exc:
        return f"ERRO ao executar tool '{name}': {exc}"
