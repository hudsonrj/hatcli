"""Exemplo de skill customizada (fora do pacote principal).

Coloque este arquivo (ou similares) em uma pasta de skills customizadas e
registre-as na inicialização da hatcli para estendê-la com suas próprias
capacidades.
"""

from __future__ import annotations

from hatcli.tools import write_file, run_shell


def criar_projeto_python(args: str) -> str:
    """Cria um mini-projeto Python com pacote, teste e README."""
    nome = args.strip() or "meu_projeto"
    write_file(f"{nome}/__init__.py", f'"""Pacote {nome}."""\n')
    write_file(
        f"{nome}/modulo.py",
        'def saudar():\n    return "Olá do pacote ' + nome + '"\n',
    )
    write_file(f"{nome}/teste_modulo.py", 'from .modulo import saudar\n\ndef test_saudar():\n    assert saudar()\n')
    write_file(f"{nome}/README.md", f"# {nome}\n\nProjeto gerado pela hatcli.\n")
    run_shell(f"ls -la {nome}")
    return f"Projeto '{nome}' criado com sucesso."
