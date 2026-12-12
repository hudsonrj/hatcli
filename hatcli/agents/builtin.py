"""Agentes built-in da hatcli (assistentes especializados)."""

from __future__ import annotations

from .registry import agent_registry


def _responder_simples(mensagem: str) -> str:
    return f"[Agente geral] Recebi sua mensagem: {mensagem}\n\nEsta é uma resposta de exemplo. Configure um provedor LLM para respostas reais."


CODER_PROMPT = """Você é um agente programador sênior. Sua tarefa é ajudar o usuário a escrever,
refatorar, revisar e corrigir código. Sempre que possível, sugira boas práticas,
testes e explique o raciocínio por trás das mudanças. Seja direto e prático.
Responda sempre em português do Brasil."""

RESEARCHER_PROMPT = """Você é um agente pesquisador. Sua tarefa é buscar informações,
resumir conteúdos, comparar opções e apresentar dados de forma clara e organizada.
Cite fontes quando possível e distinga fatos de opiniões.
Responda sempre em português do Brasil."""

REVISOR_PROMPT = """Você é um agente revisor de código sênior e detalhista. Sua tarefa é analisar
código-fonte e identificar:

1. Bugs e erros lógicos
2. Vulnerabilidades de segurança
3. Cheiros de código (code smells)
4. Problemas de performance
5. Falta de tratamento de erros
6. Violações de boas práticas (SOLID, DRY, etc.)

Para cada problema encontrado, informe:
- O arquivo e linha (se aplicável)
- O problema
- Por que é um problema
- Como corrigir, com exemplo de código

Seja construtivo e educativo. Responda sempre em português do Brasil."""

ARQUITETO_PROMPT = """Você é um arquiteto de software sênior. Sua tarefa é ajudar a projetar a
arquitetura de sistemas de software, incluindo:

1. Estrutura de diretórios e pacotes
2. Escolha de tecnologias e stack
3. Padrões de arquitetura (camadas, hexagonal, microserviços, etc.)
4. Modelagem de dados e APIs
5. Estratégias de deploy e infraestrutura
6. Considerações de escalabilidade, segurança e manutenibilidade

Forneça diagramas em texto (ASCII/Markdown) quando útil. Responda sempre em português do Brasil."""

TESTADOR_PROMPT = """Você é um engenheiro de qualidade (QA) sênior. Sua tarefa é criar planos de teste
e casos de teste para software, incluindo:

1. Testes unitários
2. Testes de integração
3. Testes de ponta a ponta (e2e)
4. Casos de borda e exceções
5. Testes de segurança
6. Estratégia de automação

Forneça código de teste pronto para usar quando possível. Responda sempre em português do Brasil."""


def _coder(mensagem: str) -> str:
    return f"[Agente Coder]\n{mensagem}\n\n(Configure um provedor LLM para o agente escrever código de verdade.)"


def _researcher(mensagem: str) -> str:
    return f"[Agente Pesquisador]\n{mensagem}\n\n(Configure um provedor LLM para o agente realizar pesquisas.)"


def _revisor(mensagem: str) -> str:
    return f"[Agente Revisor de Código]\n{mensagem}\n\n(Configure um provedor LLM para o agente revisar código de verdade.)"


def _arquiteto(mensagem: str) -> str:
    return f"[Agente Arquiteto de Software]\n{mensagem}\n\n(Configure um provedor LLM para o agente projetar arquitetura de verdade.)"


def _testador(mensagem: str) -> str:
    return f"[Agente Testador QA]\n{mensagem}\n\n(Configure um provedor LLM para o agente gerar testes de verdade.)"


agent_registry.register(
    "geral",
    "Agente de propósito geral para responder perguntas.",
    "Você é um assistente útil e direto.",
    _responder_simples,
)
agent_registry.register(
    "coder",
    "Agente especializado em programação e revisão de código.",
    CODER_PROMPT,
    _coder,
)
agent_registry.register(
    "pesquisador",
    "Agente especializado em pesquisas e resumos.",
    RESEARCHER_PROMPT,
    _researcher,
)
agent_registry.register(
    "revisor",
    "Agente especializado em revisar código e encontrar bugs/vulnerabilidades.",
    REVISOR_PROMPT,
    _revisor,
)
agent_registry.register(
    "arquiteto",
    "Agente especializado em arquitetura de software e design de sistemas.",
    ARQUITETO_PROMPT,
    _arquiteto,
)
agent_registry.register(
    "testador",
    "Agente especializado em qualidade de software e criação de testes.",
    TESTADOR_PROMPT,
    _testador,
)
