"""Skills built-in da hatcli (exemplos prontos para uso)."""

from __future__ import annotations

import ast
import operator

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


_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
    ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _eval(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval(node.left), _eval(node.right)
        # potências enormes travariam o processo
        if isinstance(node.op, ast.Pow) and (abs(right) > 1000 or abs(left) > 1e6):
            raise ValueError("potência grande demais")
        return _OPS[type(node.op)](left, right)
    raise ValueError("use apenas números e operadores + - * / // % ** ( )")


def _calcular(args: str) -> str:
    """Calcula uma expressão matemática."""
    expressao = args.strip()
    if not expressao:
        return "Informe uma expressao matematica. Ex: 2 + 3 * 4"
    try:
        return f"{expressao} = {_eval(ast.parse(expressao, mode='eval').body)}"
    except Exception as exc:
        return f"Expressao invalida: {exc}"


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


# Registra as skills built-in
skill_registry.register("ola", "Saudação simples de exemplo.", _hello, safe=True)
skill_registry.register("contar_palavras", "Conta palavras e caracteres de um texto.", _contar_palavras, safe=True)
skill_registry.register("inverter", "Inverte uma string de texto.", _inverter, safe=True)
skill_registry.register("maiusculo", "Converte texto para maiúsculas.", _maiusculo, safe=True)
skill_registry.register("data_hora", "Exibe a data e hora atual.", _data_hora, safe=True)
skill_registry.register("calcular", "Calcula uma expressão matemática simples.", _calcular, safe=True)
skill_registry.register("listar_diretorio", "Lista o conteúdo de um diretório.", _listar_diretorio, safe=True)
