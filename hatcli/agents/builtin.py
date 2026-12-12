"""Agentes built-in da hatcli (exemplos prontos para uso)."""

from __future__ import annotations

from .registry import agent_registry


def _responder_simples(mensagem: str) -> str:
    return f"[Agente geral] Recebi sua mensagem: {mensagem}\n\nEsta é uma resposta de exemplo. Configure um provedor LLM para respostas reais."


CODER_PROMPT = """Você é um agente programador sênior. Sua tarefa é ajudar o usuário a escrever,
refatorar, revisar e corrigir código. Sempre que possível, sugira boas práticas,
testes e explique o raciocínio por trás das mudanças. Seja direto e prático."""

RESEARCHER_PROMPT = """Você é um agente pesquisador. Sua tarefa é buscar informações,
resumir conteúdos, comparar opções e apresentar dados de forma clara e organizada.
Cite fontes quando possível e distinga fatos de opiniões."""


def _coder(mensagem: str) -> str:
    return f"[Agente Coder]\n{mensagem}\n\n(Configure um provedor LLM para o agente escrever código de verdade.)"


def _researcher(mensagem: str) -> str:
    return f"[Agente Pesquisador]\n{mensagem}\n\n(Configure um provedor LLM para o agente realizar pesquisas.)"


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
