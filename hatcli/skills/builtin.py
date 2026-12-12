"""Skills built-in da hatcli (exemplos prontos para uso)."""

from __future__ import annotations

from .registry import skill_registry


def _hello(args: str) -> str:
    nome = args.strip() or "mundo"
    return f"Olá, {nome}! Esta é uma skill built-in da hatcli."


def _contar_palavras(args: str) -> str:
    texto = args.strip()
    if not texto:
        return "Informe um texto para contar as palavras."
    palavras = texto.split()
    return f"O texto tem {len(palavras)} palavra(s) e {len(texto)} caractere(s)."


def _inverter(args: str) -> str:
    return args.strip()[::-1]


def _maiusculo(args: str) -> str:
    return args.strip().upper()


# Registra as skills built-in
skill_registry.register("ola", "Saudação simples de exemplo.", _hello)
skill_registry.register("contar_palavras", "Conta palavras e caracteres de um texto.", _contar_palavras)
skill_registry.register("inverter", "Inverte uma string de texto.", _inverter)
skill_registry.register("maiusculo", "Converte texto para maiúsculas.", _maiusculo)
