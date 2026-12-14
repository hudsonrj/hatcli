"""Skill Creator - Cria novas skills dinamicamente para a hatcli.

Inspirado na skill-creator da Anthropic (anthropics/skills).
Permite criar, testar, avaliar e melhorar skills de forma iterativa.
"""

from __future__ import annotations

import ast
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

from .. import paths
from .registry import skill_registry


def _skills_dir() -> Path:
    return paths.home() / "skills"


def _interview_intent(args: str) -> str:
    """Etapa 1: Captura a intenção da skill através de perguntas estruturadas."""
    return """🎯 SKILL CREATOR - Etapa 1: Captura de Intenção

Responda as seguintes perguntas para definir sua nova skill:

1. Qual é o nome da skill? (ex: revisor_de_seguranca, gerador_de_testes)
2. O que essa skill deve fazer? Descreva em uma frase.
3. Quando ela deve ser disparada? (quais frases/contextos do usuário)
4. Qual é o formato de saída esperado?
5. Você quer criar casos de teste para verificar se ela funciona?

Após responder, use a próxima etapa para escrever a skill."""


def _write_skill(args: str) -> str:
    """Etapa 2: Escreve o arquivo da skill com base nas respostas da entrevista."""
    try:
        dados = json.loads(args)
    except Exception:
        return """ERRO: Forneça um JSON com os campos: nome, descricao, funcao, quando_usar

Exemplo:
{"nome": "revisor_seguranca", "descricao": "Revisa código em busca de vulnerabilidades de segurança", "funcao": "def revisor(args): return 'Análise completa de segurança', "quando_usar": "quando o usuário pedir para revisar código de segurança"}"""

    nome = dados.get("nome", "").strip()
    descricao = dados.get("descricao", "").strip()
    funcao_codigo = dados.get("funcao", "").strip()
    quando_usar = dados.get("quando_usar", "")

    if not nome or not descricao:
        return "ERRO: 'nome' e 'descricao' são obrigatórios."

    # Valida o nome da skill (apenas alfanumérico e underscore)
    if not re.match(r"^[a-z][a-z0-9_]*$", nome):
        return f"ERRO: Nome '{nome}' inválido. Use apenas letras minúsculas, números e underline, começando com letra."

    descricao = " ".join(descricao.replace('"', "'").replace("\\", "/").split())
    quando_usar = str(quando_usar).replace('"', "'").replace("\\", "/")

    # Cria a função da skill
    if funcao_codigo:
        funcao_def = funcao_codigo
    else:
        funcao_def = f'def {nome}(args: str) -> str:\n    return f"Skill {nome} executada com: {{args}}"'

    codigo_skill = f'''"""Skill customizada: {nome}

{descricao}

Quando usar: {quando_usar}
"""

from hatcli.skills.registry import skill_registry

{funcao_def}

skill_registry.register(
    "{nome}",
    "{descricao}",
    {nome},
)
'''

    # Salva o arquivo
    try:
        ast.parse(codigo_skill)
    except SyntaxError as exc:
        return f"ERRO: o código da função tem erro de sintaxe: {exc}"

    _skills_dir().mkdir(parents=True, exist_ok=True)
    arquivo = _skills_dir() / f"{nome}.py"
    arquivo.write_text(codigo_skill, encoding="utf-8")

    return f"""✅ SKILL CRIADA - Etapa 2 concluída

Arquivo salvo: {arquivo}

Conteúdo:
{codigo_skill}

Próximo passo: use a etapa de teste para validar a skill com exemplos."""


def _test_skill(args: str) -> str:
    """Etapa 3: Testa uma skill com prompts de exemplo e compara resultados."""
    try:
        dados = json.loads(args)
    except Exception:
        return """ERRO: Forneça um JSON com: nome_skill, prompts_de_teste

Exemplo:
{"nome_skill": "revisor_seguranca", "prompts_de_teste": ["revise este código Python", "analise vulnerabilidades"]}"""

    nome_skill = dados.get("nome_skill", "").strip()
    prompts = dados.get("prompts_de_teste", [])

    if not nome_skill:
        return "ERRO: 'nome_skill' é obrigatório."
    if not prompts:
        return "ERRO: Informe pelo menos um prompt de teste em 'prompts_de_teste'."

    resultados = []
    for i, prompt in enumerate(prompts, 1):
        resultado = skill_registry.run(nome_skill, prompt)
        status = "✅ OK" if resultado.ok else "❌ ERRO"
        saida = resultado.output if resultado.ok else (resultado.error or "erro desconhecido")
        resultados.append(f"  Teste {i}: {status}\n    Prompt: {prompt}\n    Saída: {saida[:200]}")

    return f"""🧪 SKILL CREATOR - Etapa 3: Testes

Skill testada: {nome_skill}

{chr(10).join(resultados)}

Próximo passo: se os resultados estiverem corretos, a skill está pronta para uso.
Se não, use a etapa de melhoria para ajustar."""


def _evaluate_skill(args: str) -> str:
    """Etapa 4: Cria avaliações quantitativas para a skill."""
    try:
        dados = json.loads(args)
    except Exception:
        return """ERRO: Forneça um JSON com: nome_skill, casos_teste

Exemplo:
{"nome_skill": "calcular", "casos_teste": [{"entrada": "2+2", "esperado": "4"}, {"entrada": "10*5", "esperado": "50"}]}"""

    nome_skill = dados.get("nome_skill", "").strip()
    casos = dados.get("casos_teste", [])

    if not nome_skill:
        return "ERRO: 'nome_skill' é obrigatório."
    if not casos:
        return "ERRO: Informe pelo menos um caso de teste em 'casos_teste'."

    aprovados = 0
    falhados = 0
    detalhes = []

    for i, caso in enumerate(casos, 1):
        entrada = caso.get("entrada", "")
        esperado = caso.get("esperado", "")
        resultado = skill_registry.run(nome_skill, entrada)
        obtido = resultado.output.strip() if resultado.ok else str(resultado.error or "")

        if esperado.lower() in obtido.lower():
            aprovados += 1
            status = "✅ APROVADO"
        else:
            falhados += 1
            status = "❌ FALHOU"

        detalhes.append(f"  Caso {i}: {status}\n    Entrada: {entrada}\n    Esperado: {esperado}\n    Obtido: {obtido[:100]}")

    total = len(casos)
    percentual = round((aprovados / total) * 100, 1) if total > 0 else 0

    return f"""📊 SKILL CREATOR - Etapa 4: Avaliação Quantitativa

Skill: {nome_skill}
Resultados: {aprovados}/{total} aprovados ({percentual}%)

{chr(10).join(detalhes)}

{"🎉 Skill aprovada! Pronto para uso." if falhados == 0 else "⚠️  Alguns casos falharam. Considere ajustar a skill."}"""


def _improve_skill(args: str) -> str:
    """Etapa 5: Reescreve a skill baseado em feedback de avaliação."""
    try:
        dados = json.loads(args)
    except Exception:
        return """ERRO: Forneça um JSON com: nome_skill, feedback, nova_funcao

Exemplo:
{"nome_skill": "revisor_seguranca", "feedback": "não detecta SQL injection", "nova_funcao": "def revisor_seguranca(args): return 'Detecta SQL injection e XSS'"}"""

    nome_skill = dados.get("nome_skill", "").strip()
    feedback = dados.get("feedback", "").strip()
    nova_funcao = dados.get("nova_funcao", "").strip()

    if not nome_skill:
        return "ERRO: 'nome_skill' é obrigatório."

    if not re.match(r"^[a-z][a-z0-9_]*$", nome_skill):
        return f"ERRO: Nome '{nome_skill}' inválido."
    feedback = feedback.replace('"', "'").replace("\\", "/")
    arquivo = _skills_dir() / f"{nome_skill}.py"
    if not arquivo.exists():
        return f"ERRO: Skill '{nome_skill}' não encontrada em {arquivo}"

    # Lê o conteúdo atual para preservar metadados
    conteudo_atual = arquivo.read_text(encoding="utf-8")

    # Extrai a descrição existente
    descricao_match = re.search(r'"""(.*?)"""', conteudo_atual, re.DOTALL)
    descricao = descricao_match.group(1).strip() if descricao_match else "Skill atualizada"

    try:
        if nova_funcao:
            novo_codigo = f'''"""Skill customizada: {nome_skill}

{descricao}

Atualizado com feedback: {feedback}
"""

from hatcli.skills.registry import skill_registry

{nova_funcao}

skill_registry.register(
    "{nome_skill}",
    "{descricao}",
    {nome_skill},
)
'''
            ast.parse(novo_codigo)
            arquivo.write_text(novo_codigo, encoding="utf-8")
            return f"""✅ SKILL CRIADA - Etapa 5: Melhoria concluída

Skill '{nome_skill}' atualizada com sucesso.
Feedback aplicado: {feedback}

Arquivo: {arquivo}

Próximo passo: execute a etapa de teste novamente para verificar as melhorias."""
        else:
            return f"ERRO: 'nova_funcao' é obrigatório para atualizar a skill '{nome_skill}'."
    except Exception as exc:
        return f"ERRO ao melhorar skill: {exc}"


def _list_created_skills(args: str = "") -> str:
    """Lista todas as skills customizadas criadas."""
    skills = sorted(_skills_dir().glob("*.py"))

    if not skills:
        return "Nenhuma skill customizada encontrada em ~/.hatcli/skills"

    linhas = ["📋 Skills Customizadas Criadas:\n"]
    for i, arquivo in enumerate(skills, 1):
        linhas.append(f"  {i}. {arquivo.stem} ({arquivo.name})")

    return "\n".join(linhas)


# Registra as skills do Skill Creator
skill_registry.register("skill_creator_interview", "Captura a intenção para criar uma nova skill.", _interview_intent, safe=True)
skill_registry.register("skill_creator_write", "Escreve o arquivo da skill com base nos dados fornecidos.", _write_skill)
skill_registry.register("skill_creator_test", "Testa uma skill com prompts de exemplo.", _test_skill)
skill_registry.register("skill_creator_evaluate", "Cria avaliações quantitativas para a skill.", _evaluate_skill)
skill_registry.register("skill_creator_improve", "Reescreve a skill baseado em feedback de avaliação.", _improve_skill)
skill_registry.register("skill_creator_list", "Lista todas as skills customizadas criadas.", _list_created_skills, safe=True)

# Registra a skill principal "skill_creator" como ponto de entrada
skill_registry.register(
    "skill_creator",
    "Cria novas skills, modifica e melhora existentes, e mede performance. Use quando quiser criar uma skill do zero, editar ou otimizar uma skill existente.",
    _interview_intent, safe=True)
