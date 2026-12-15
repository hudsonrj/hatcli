"""Segurança: lista de bloqueio + confirmação antes de ações que alteram algo.

A lista de bloqueio pega acidentes óbvios, mas qualquer lista assim pode ser
contornada. A proteção real é a confirmação do usuário (Permissions).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional


@dataclass
class SecurityRule:
    pattern: str
    reason: str
    regex: re.Pattern = field(init=False)

    def __post_init__(self) -> None:
        self.regex = re.compile(self.pattern, re.IGNORECASE)


# rm com -r em qualquer ordem/forma, apontando para /, ~ ou $HOME inteiros
_RM_ROOT = (
    r"\brm\b(?=[^;&|\n]*\s(?:-[a-z]*r[a-z]*|--recursive)\b)[^;&|\n]*\s"
    r"[\"']?(?:/|~|\$HOME|\$\{HOME\})(?:/?\*|/)?[\"']?(?:/\*?)?(?=\s|$|;|&|\|)"
)
_RM_SYSTEM = (
    r"\brm\b(?=[^;&|\n]*\s(?:-[a-z]*r[a-z]*|--recursive)\b)[^;&|\n]*\s"
    r"/(?:bin|boot|dev|etc|home|lib|lib64|proc|root|sbin|sys|usr|var)/?\*?(?=\s|$|;|&|\|)"
)


class SecurityPolicy:
    def __init__(self) -> None:
        self.rules: list[SecurityRule] = []
        for pattern, reason in (
            (_RM_ROOT, "remoção recursiva da raiz ou do home"),
            (_RM_SYSTEM, "remoção recursiva de pasta do sistema"),
            (r":\s*\(\s*\)\s*\{[^}]*\|[^}]*&[^}]*\}", "fork bomb"),
            (r"\bmkfs(\.\w+)?\b", "formatação de disco (mkfs)"),
            (r"\bdd\b[^;&|\n]*\bof=\s*/dev/(?!null)", "escrita direta em dispositivo"),
            (r">\s*/dev/(sd|hd|vd|nvme)", "redirecionamento direto para disco"),
            (r"\bchmod\b[^;&|\n]*(-R|--recursive)[^;&|\n]*\b777\s+/(?=\s|$)", "chmod 777 recursivo na raiz"),
            (r"(^|[;&|]\s*|\bsudo\s+)(shutdown|reboot|halt|poweroff)\b", "desligamento/reinício do sistema"),
            (r"\b(curl|wget)\b[^;\n]*\|\s*(sudo\s+(-\S+\s+)*)?(ba|z|da)?sh\b", "pipe remoto para shell"),
        ):
            self.add_rule(pattern, reason)

    def add_rule(self, pattern: str, reason: str) -> None:
        self.rules.append(SecurityRule(pattern, reason))

    def check(self, command: str) -> tuple[bool, Optional[str]]:
        for rule in self.rules:
            if rule.regex.search(command):
                return True, rule.reason
        return False, None

    def is_safe(self, command: str) -> bool:
        return not self.check(command)[0]


security_policy = SecurityPolicy()


def is_sensitive_path(path: str) -> bool:
    """Arquivos fora do projeto ou que costumam guardar segredos."""
    p = Path(path).expanduser()
    name = p.name.lower()
    if name.startswith(".env") and name != ".env.example":
        return True
    if name in {"id_rsa", "id_ed25519", "credentials", ".netrc", ".npmrc", ".pypirc"}:
        return True
    try:
        p.resolve().relative_to(Path.cwd().resolve())
    except (ValueError, OSError):
        return True
    return False


# confirm(nome, resumo) -> "yes" | "always" | "no"
Confirm = Callable[[str, str], str]


class Permissions:
    """mode: 'ask' (pergunta), 'auto' (aprova tudo), 'readonly' (nega alterações)."""

    def __init__(self, mode: str = "ask", confirm: Optional[Confirm] = None) -> None:
        self.mode = mode
        self.confirm = confirm
        self.always: set[str] = set()

    RANK = {"readonly": 0, "plan": 0, "ask": 1, "edits": 2, "auto": 3}

    def restrict(self, requested: str) -> str:
        """O modo efetivo para um agente/rotina: pode ser mais restrito, nunca mais solto."""
        if not requested or self.RANK.get(requested, 99) > self.RANK.get(self.mode, 0):
            return self.mode
        return requested

    def allow(self, name: str, summary: str, once_only: bool = False, force: bool = False) -> bool:
        """force: a política manda perguntar sempre, até no modo auto e mesmo que já tenha dito "sempre"."""
        if force:
            if self.mode in ("readonly", "plan") or self.confirm is None:
                return False
            return self.confirm(name, summary) in ("yes", "always")
        if self.mode == "auto":
            return True
        if self.mode in ("readonly", "plan") or self.confirm is None:
            return False
        if name in self.always and not once_only:
            return True
        answer = self.confirm(name, summary)
        if answer == "always":
            self.always.add(name)
        return answer in ("yes", "always")
