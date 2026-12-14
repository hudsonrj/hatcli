"""Inclusão de arquivos na mensagem com @caminho."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

MAX_FILE_CHARS = 100_000

# só vale no início ou depois de espaço/parêntese: e-mails ficam de fora
FILE_PATTERN = re.compile(r"(?<![^\s(\[\"'])@([^\s\"'()\[\]]+)")


@dataclass
class ContextReference:
    path: str
    content: str
    error: Optional[str] = None


def _looks_like_path(text: str) -> bool:
    return "/" in text or bool(re.search(r"\.\w{1,8}$", text))


def inject_context(message: str) -> tuple[str, list[ContextReference]]:
    """Anexa o conteúdo dos arquivos citados; retorna (mensagem, referências)."""
    refs: dict[str, ContextReference] = {}
    for match in FILE_PATTERN.finditer(message):
        path = match.group(1).rstrip(".,;:!?")
        p = Path(path).expanduser()
        if not path or path in refs:
            continue
        if p.is_file():
            try:
                content = p.read_text(encoding="utf-8", errors="replace")
                if len(content) > MAX_FILE_CHARS:
                    content = content[:MAX_FILE_CHARS] + "\n[... arquivo truncado ...]"
                refs[path] = ContextReference(path, content)
            except OSError as exc:
                refs[path] = ContextReference(path, "", str(exc))
        elif _looks_like_path(path):
            refs[path] = ContextReference(path, "", f"Arquivo não encontrado: {path}")
        # caso contrário é um decorator ou menção (@property, @fulano): ignora

    blocks = [
        f"--- Conteúdo de @{r.path} ---\n{r.content}\n--- Fim de @{r.path} ---"
        for r in refs.values()
        if not r.error
    ]
    processed = "\n\n".join([message, *blocks]) if blocks else message
    return processed, list(refs.values())
