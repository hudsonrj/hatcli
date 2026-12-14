"""FundSkills - Habilidades fundamentais essenciais da hatcli.

Inspirado nas "fundamental skills" da Anthropic. São as skills básicas
que todo agente de programação precisa para operar com autonomia.
"""

from __future__ import annotations

from .registry import skill_registry
from ..tools import read_file, write_file, run_shell, grep_files
from ..security import security_policy
from .builtin import _calcular, _data_hora, _listar_diretorio, _hello, _inverter, _maiusculo, _contar_palavras


def _ler_arquivo(args: str) -> str:
    """Lê o conteúdo de um arquivo de texto."""
    return read_file(args.strip())


def _escrever_arquivo(args: str) -> str:
    """Escreve conteúdo em um arquivo. Formato: caminho||conteudo."""

    texto = args.strip()
    if "||" not in texto:
        return "ERRO: use o formato 'caminho||conteudo'"

    caminho, conteudo = texto.split("||", 1)
    return write_file(caminho.strip(), conteudo.strip())


def _executar_comando(args: str) -> str:
    """Executa um comando de shell."""
    bloqueado, motivo = security_policy.check(args)
    if bloqueado:
        return f"ERRO de segurança: {motivo}"
    return run_shell(args.strip())


def _buscar_texto(args: str) -> str:
    """Busca por padrão de texto em arquivos. Formato: padrao||caminho||incluir."""

    texto = args.strip()
    partes = texto.split("||")
    padrao = partes[0].strip() if len(partes) > 0 else ""
    caminho = partes[1].strip() if len(partes) > 1 else "."
    incluir = partes[2].strip() if len(partes) > 2 else None

    if not padrao:
        return "ERRO: informe o padrão de busca"
    return grep_files(padrao, path=caminho, include=incluir)


def _criar_estrutura_projeto(args: str) -> str:
    """Cria a estrutura básica de um projeto Python."""
    nome = args.strip() or "meu_projeto"

    write_file(f"{nome}/__init__.py", f'"""Pacote {nome}."""\n')
    write_file(
        f"{nome}/modulo.py",
        f'def ola():\n    return "Olá do pacote {nome}"\n',
    )
    write_file(f"{nome}/teste_modulo.py", f'from .modulo import ola\n\ndef test_ola():\n    assert ola()\n')
    write_file(f"{nome}/README.md", f"# {nome}\n\nProjeto gerado pela hatcli.\n")
    write_file(f"{nome}/.gitignore", "__pycache__/\n*.pyc\n.env\n.venv/\n")

    return f"Projeto '{nome}' criado com estrutura completa."


# Registra as FundSkills
skill_registry.register("fs_ler_arquivo", "Lê o conteúdo de um arquivo de texto.", _ler_arquivo)
skill_registry.register("fs_escrever_arquivo", "Escreve conteúdo em um arquivo (formato: caminho||conteudo).", _escrever_arquivo)
skill_registry.register("fs_executar_comando", "Executa um comando de shell no sistema.", _executar_comando)
skill_registry.register("fs_buscar_texto", "Busca padrão de texto em arquivos (formato: padrao||caminho||incluir).", _buscar_texto)
skill_registry.register("fs_criar_projeto", "Cria a estrutura básica de um projeto Python.", _criar_estrutura_projeto)

# Re-exporta as skills built-in como fundskills também
skill_registry.register("fs_calcular", "Calcula uma expressão matemática simples.", _calcular, safe=True, hidden=True)
skill_registry.register("fs_data_hora", "Exibe a data e hora atual.", _data_hora, safe=True, hidden=True)
skill_registry.register("fs_listar_diretorio", "Lista o conteúdo de um diretório.", _listar_diretorio, safe=True, hidden=True)
skill_registry.register("fs_ola", "Saudação de exemplo.", _hello, safe=True, hidden=True)
skill_registry.register("fs_inverter", "Inverte uma string de texto.", _inverter, safe=True, hidden=True)
skill_registry.register("fs_maiusculo", "Converte texto para maiúsculas.", _maiusculo, safe=True, hidden=True)
skill_registry.register("fs_contar_palavras", "Conta palavras e caracteres de um texto.", _contar_palavras, safe=True, hidden=True)
