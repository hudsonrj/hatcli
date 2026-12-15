"""Ferramentas nativas que o LLM pode chamar."""

from __future__ import annotations

import glob as globmod
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

MAX_OUTPUT = 30_000
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".hatcli", "dist", "build"}


def _clip(text: str) -> str:
    if len(text) <= MAX_OUTPUT:
        return text
    half = MAX_OUTPUT // 2
    return f"{text[:half]}\n\n[... {len(text) - MAX_OUTPUT} caracteres omitidos ...]\n\n{text[-half:]}"


def _cmd_timeout() -> int:
    try:
        return max(10, int(os.getenv("HATCLI_CMD_TIMEOUT", "900")))
    except ValueError:
        return 900


def run_shell(command: str, cwd: str | None = None) -> str:
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd or os.getcwd(),
            capture_output=True,
            text=True,
            errors="replace",
            stdin=subprocess.DEVNULL,
            timeout=_cmd_timeout(),
        )
    except subprocess.TimeoutExpired:
        return f"ERRO: comando excedeu o tempo limite de {_cmd_timeout()}s (HATCLI_CMD_TIMEOUT aumenta)"
    except Exception as exc:
        return f"ERRO ao executar comando: {exc}"
    parts = []
    if result.stdout:
        parts.append(f"STDOUT:\n{result.stdout}")
    if result.stderr:
        parts.append(f"STDERR:\n{result.stderr}")
    parts.append(f"CODIGO DE SAIDA: {result.returncode}")
    return _clip("\n".join(parts))


def read_file(path: str) -> str:
    try:
        p = Path(path).expanduser()
        if not p.is_file():
            return f"ERRO: arquivo nao encontrado: {path}"
        return _clip(p.read_text(encoding="utf-8", errors="replace"))
    except Exception as exc:
        return f"ERRO ao ler {path}: {exc}"


def write_file(path: str, content: str) -> str:
    try:
        p = Path(path).expanduser()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Arquivo escrito com sucesso: {path} ({len(content)} caracteres)"
    except Exception as exc:
        return f"ERRO ao escrever {path}: {exc}"


def edit_file(path: str, old_text: str, new_text: str) -> str:
    try:
        p = Path(path).expanduser()
        text = p.read_text(encoding="utf-8")
        count = text.count(old_text) if old_text else 0
        if count != 1:
            return f"ERRO: o trecho deve ocorrer exatamente 1 vez em {path} (ocorre {count})"
        p.write_text(text.replace(old_text, new_text), encoding="utf-8")
        return f"Arquivo editado com sucesso: {path}"
    except Exception as exc:
        return f"ERRO ao editar {path}: {exc}"


def _skipped(path: Path, base: Path) -> bool:
    return any(part in SKIP_DIRS for part in path.relative_to(base).parts[:-1])


def list_files(pattern: str, cwd: str | None = None) -> str:
    try:
        base = Path(cwd or os.getcwd())
        found = []
        for match in globmod.glob(os.path.join(str(base), pattern), recursive=True):
            p = Path(match)
            if base in p.parents and _skipped(p, base):
                continue
            found.append(match)
        if not found:
            return "(nenhum arquivo encontrado)"
        return _clip("\n".join(sorted(found)))
    except Exception as exc:
        return f"ERRO ao listar arquivos: {exc}"


def grep_files(pattern: str, path: str = ".", include: str | None = None) -> str:
    try:
        regex = re.compile(pattern)
        base = Path(path)
        results: list[str] = []
        for root, dirs, files in os.walk(base):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                p = Path(root) / name
                if name.startswith(".env") or (include and not p.match(include)):
                    continue
                try:
                    if p.stat().st_size > 1_000_000:
                        continue
                    text = p.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                for i, line in enumerate(text.splitlines(), start=1):
                    if regex.search(line):
                        results.append(f"{p}:{i}: {line[:200]}")
                if len(results) >= 100:
                    return "\n".join(results[:100])
        return "\n".join(results) or "(nenhuma correspondencia encontrada)"
    except Exception as exc:
        return f"ERRO na busca: {exc}"


def save_report(path: str, content: str) -> str:
    from . import documents

    try:
        return documents.save(path, content)
    except ValueError as exc:
        return f"ERRO: {exc}"


def _tool(fn, description: str, required: list[str], **props: str) -> dict[str, Any]:
    return {
        "fn": fn,
        "name": fn.__name__,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": {k: {"type": "string", "description": v} for k, v in props.items()},
            "required": required,
        },
    }


NATIVE_TOOLS: dict[str, dict[str, Any]] = {
    t["name"]: t
    for t in (
        _tool(run_shell, "Executa um comando de shell no terminal.", ["command"],
              command="Comando a executar", cwd="Diretorio de trabalho (opcional)"),
        _tool(read_file, "Lê o conteúdo de um arquivo de texto.", ["path"], path="Caminho do arquivo"),
        _tool(write_file, "Cria ou sobrescreve um arquivo.", ["path", "content"],
              path="Caminho do arquivo", content="Conteúdo completo"),
        _tool(save_report, "Salva um relatório ou documento para pessoas (não código): escreva o conteúdo em Markdown "
                           "(títulos #, listas, tabelas | a | b |, **negrito**) e o formato vem da extensão do arquivo: "
                           ".docx (Word), .xlsx (Excel: cada tabela vira uma aba), .html, .csv (primeira tabela), .md.",
              ["path", "content"], path="Caminho com extensão, ex. relatorios/status-semanal.docx",
              content="Conteúdo em Markdown"),
        _tool(edit_file, "Substitui um trecho único de um arquivo.", ["path", "old_text", "new_text"],
              path="Caminho do arquivo", old_text="Trecho exato atual", new_text="Novo trecho"),
        _tool(list_files, "Lista arquivos por padrão glob.", ["pattern"],
              pattern="Padrão glob, ex. '**/*.py'", cwd="Diretório base (opcional)"),
        _tool(grep_files, "Busca um padrão regex nos arquivos do projeto.", ["pattern"],
              pattern="Padrão regex", path="Diretório base (padrão '.')", include="Filtro, ex. '*.py'"),
    )
}

TOOL_DEFS = [{k: v[k] for k in ("name", "description", "parameters")} for v in NATIVE_TOOLS.values()]


def execute_tool(name: str, arguments: dict[str, Any]) -> str:
    entry = NATIVE_TOOLS.get(name)
    if not entry:
        return f"ERRO: tool desconhecida '{name}'"
    try:
        result = entry["fn"](**arguments)
        return result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
    except TypeError as exc:
        return f"ERRO de parametros na tool '{name}': {exc}"
    except Exception as exc:
        return f"ERRO ao executar tool '{name}': {exc}"
