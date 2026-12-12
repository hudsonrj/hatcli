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


def _data_hora(_args: str = "") -> str:
    from datetime import datetime

    return datetime.now().strftime("%d/%m/%Y %H:%M:%S")


def _calcular(args: str) -> str:
    """Calcula uma expressão matematica simples (apenas operacoes basicas)."""
    expressao = args.strip()
    if not expressao:
        return "Informe uma expressao matematica. Ex: 2 + 3 * 4"
    # Permite apenas numeros, operadores basicos e espacos para seguranca
    if not re.match(r"^[0-9\s\+\-\*\/\.\(\)]+$", expressao):
        return "Expressao invalida. Use apenas numeros e operadores + - * / ( )"
    try:
        resultado = eval(expressao, {"__builtins__": {}}, {})
        return f"{expressao} = {resultado}"
    except Exception as exc:  # pragma: no cover
        return f"Erro ao calcular: {exc}"


def _listar_diretorio(args: str = "") -> str:
    """Lista o conteúdo de um diretorio."""
    import os

    caminho = args.strip() or "."
    try:
        itens = os.listdir(caminho)
        if not itens:
            return f"Diretorio vazio: {caminho}"
        linhas = [f"Diretorio: {caminho}"]
        for item in sorted(itens):
            caminho_completo = os.path.join(caminho, item)
            if os.path.isdir(caminho_completo):
                linhas.append(f"  [dir]  {item}/")
            else:
                tamanho = os.path.getsize(caminho_completo)
                linhas.append(f"  [file] {item} ({tamanho} bytes)")
        return "\n".join(linhas)
    except Exception as exc:  # pragma: no cover
        return f"Erro ao listar diretorio: {exc}"


import re  # noqa: E402

# Registra as skills built-in
skill_registry.register("ola", "Saudação simples de exemplo.", _hello)
skill_registry.register("contar_palavras", "Conta palavras e caracteres de um texto.", _contar_palavras)
skill_registry.register("inverter", "Inverte uma string de texto.", _inverter)
skill_registry.register("maiusculo", "Converte texto para maiúsculas.", _maiusculo)
skill_registry.register("data_hora", "Exibe a data e hora atual.", _data_hora)
skill_registry.register("calcular", "Calcula uma expressão matemática simples.", _calcular)
skill_registry.register("listar_diretorio", "Lista o conteúdo de um diretório.", _listar_diretorio)
