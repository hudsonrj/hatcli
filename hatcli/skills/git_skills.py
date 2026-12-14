"""Skills de integração com Git para a hatcli."""

from __future__ import annotations

import subprocess
from typing import Any

from .registry import skill_registry


def _run_git(args: list[str]) -> str:
    try:
        result = subprocess.run(
            ["git"] + args,
            capture_output=True,
            text=True,
            timeout=60,
        )
        out = result.stdout or ""
        err = result.stderr or ""
        parts = []
        if out:
            parts.append(out)
        if err:
            parts.append(err)
        parts.append(f"código de saída: {result.returncode}")
        return "\n".join(parts) if parts else "(sem saída)"
    except FileNotFoundError:
        return "ERRO: git não está instalado ou não está no PATH."
    except subprocess.TimeoutExpired:
        return "ERRO: comando git excedeu o tempo limite de 60s."
    except Exception as exc:  # pragma: no cover
        return f"ERRO ao executar git: {exc}"


def git_status(_args: str = "") -> str:
    """Mostra o estado atual do repositório Git."""
    return _run_git(["status"])


def git_log(_args: str = "") -> str:
    """Mostra o histórico de commits recentes."""
    return _run_git(["log", "--oneline", "-10"])


def git_diff(_args: str = "") -> str:
    """Mostra as diferenças não commitadas."""
    return _run_git(["diff"])


def git_branch(_args: str = "") -> str:
    """Lista as branches locais."""
    return _run_git(["branch"])


def git_commit(args: str) -> str:
    """Faz commit com a mensagem fornecida."""
    mensagem = args.strip()
    if not mensagem:
        return "ERRO: informe a mensagem do commit. Ex: hatcli skill run git_commit \"minha mensagem\""
    return _run_git(["commit", "-m", mensagem])


# Registra as skills de Git
skill_registry.register("git_status", "Mostra o estado atual do repositório Git.", git_status, safe=True)
skill_registry.register("git_log", "Mostra o histórico de commits recentes.", git_log, safe=True)
skill_registry.register("git_diff", "Mostra as diferenças não commitadas (diff).", git_diff, safe=True)
skill_registry.register("git_branch", "Lista as branches locais do repositório.", git_branch, safe=True)
skill_registry.register("git_commit", "Faz commit com a mensagem informada.", git_commit)

# Garante que este módulo seja importado para registrar as skills
__all__ = ["git_status", "git_log", "git_diff", "git_branch", "git_commit"]
