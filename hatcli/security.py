"""Validação de segurança para comandos executados pela hatcli.

Bloqueia comandos perigosos que podem danificar o sistema ou expor dados
sensiveis. É possivel adicionar regras personalizadas.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class SecurityRule:
    pattern: str
    reason: str
    regex: re.Pattern = field(init=False)

    def __post_init__(self) -> None:
        self.regex = re.compile(self.pattern, re.IGNORECASE)

    def matches(self, command: str) -> bool:
        return bool(self.regex.search(command))


class SecurityPolicy:
    """Politica de seguranca. Comandos que casam com qualquer regra sao bloqueados."""

    def __init__(self) -> None:
        self.rules: list[SecurityRule] = []
        self._default_rules()

    def _default_rules(self) -> None:
        self.add_rule(r"\brm\s+(-rf|-fr)\s+/", "rm -rf na raiz do sistema")
        self.add_rule(r"\brm\s+(-rf|-fr)\s+~", "rm -rf no home do usuario")
        self.add_rule(r":\s*\{\s*:\s*\}\s*\(\s*\)\s*&\s*", "fork bomb (:(){ :|:& };:)")
        self.add_rule(r"\bmkfs\b", "formatacao de disco (mkfs)")
        self.add_rule(r"\bdd\s+.*\bof=\s*/dev/", "escrita direta em dispositivo (dd of=/dev/)")
        self.add_rule(r"\bchmod\s+(-R)?\s+777\s+/", "permissao 777 recursiva na raiz")
        self.add_rule(r">\s*/dev/(sda|hda|vda|nvme)", "redirecionamento direto para disco")
        self.add_rule(r"\bshutdown\b|\breboot\b|\bhalt\b|\bpoweroff\b", "desligamento/reinicio do sistema")
        self.add_rule(r"\bcurl\s.*\|\s*bash\b|\bcurl\s.*\|\s*sh\b|\bwget\s.*\|\s*bash\b", "pipe remoto para shell")

    def add_rule(self, pattern: str, reason: str) -> None:
        self.rules.append(SecurityRule(pattern, reason))

    def check(self, command: str) -> tuple[bool, str | None]:
        """Retorna (bloqueado, motivo) se o comando for inseguro."""
        for rule in self.rules:
            if rule.matches(command):
                return True, rule.reason
        return False, None

    def is_safe(self, command: str) -> bool:
        blocked, _ = self.check(command)
        return not blocked


# Instancia global
security_policy = SecurityPolicy()
