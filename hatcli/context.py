"""Processamento de contexto via @arquivo.

Permite que o usuario inclua o conteúdo de arquivos na mensagem usando
a notação @caminho/arquivo.ext. O conteúdo é injetado no contexto do LLM.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .tools import read_file


@dataclass
class ContextReference:
    path: str
    content: str
    error: Optional[str] = None


FILE_PATTERN = re.compile(r"@([^\s]+)")


def extract_references(message: str) -> list[ContextReference]:
    """Encontra todas as referencias @arquivo na mensagem."""
    refs: list[ContextReference] = []
    for match in FILE_PATTERN.finditer(message):
        path = match.group(1)
        # Remove pontuacao final que nao faz parte do caminho
        path = path.rstrip(".,;:)]")
        ref = _load_reference(path)
        refs.append(ref)
    return refs


def _load_reference(path: str) -> ContextReference:
    try:
        p = Path(path)
        if not p.exists():
            return ContextReference(path=path, content="", error=f"Arquivo não encontrado: {path}")
        if not p.is_file():
            return ContextReference(path=path, content="", error=f"Não é um arquivo: {path}")
        content = p.read_text(encoding="utf-8", errors="ignore")
        return ContextReference(path=path, content=content)
    except Exception as exc:  # pragma: no cover
        return ContextReference(path=path, content="", error=str(exc))


def inject_context(message: str) -> tuple[str, list[ContextReference]]:
    """Substitui @arquivo por marcadores e retorna a mensagem processada + referencias."""
    refs = extract_references(message)
    processed = message
    for ref in refs:
        marker = f"@{ref.path}"
        if ref.error:
            replacement = f"[ERRO ao incluir @{ref.path}: {ref.error}]"
        else:
            replacement = (
                f"\n--- Conteúdo de @{ref.path} ---\n"
                f"{ref.content}\n"
                f"--- Fim de @{ref.path} ---\n"
            )
        processed = processed.replace(marker, replacement)
    return processed, refs
