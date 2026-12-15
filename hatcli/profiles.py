"""Perfis de uso: o mesmo assistente falando a língua de cada função.

O perfil muda o jeito de responder (formato, vocabulário, o que destacar) e o que o modelo enxerga:
perfis de gestão não recebem a ferramenta de terminal. Troque com `/perfil <nome>` ou `HATCLI_PROFILE`.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    key: str
    title: str
    summary: str
    style: str  # entra no prompt de sistema
    shell: bool = True  # False: sem ferramenta de terminal
    aliases: tuple[str, ...] = ()


PROFILES: dict[str, Profile] = {p.key: p for p in (
    Profile(
        "dev", "Desenvolvedor", "código, testes e terminal (o comportamento padrão)",
        "", True, ("desenvolvedor", "dev", "padrao", "padrão", "default", "programador"),
    ),
    Profile(
        "gestor", "Gestor / diretoria", "respostas executivas: conclusão primeiro, números e decisão necessária",
        "Quem lê é um gestor com pouco tempo e sem foco técnico. Comece pela CONCLUSÃO em uma ou duas frases, depois no máximo "
        "5 pontos com os números que sustentam (com unidade, período e fonte). Termine com 'Decisão necessária' ou 'Próximo passo' "
        "e os riscos principais. Sem jargão técnico: se um termo for inevitável, explique em meia frase. Nunca mostre código, "
        "comandos nem caminhos de arquivo, a menos que peçam. Prefira tabelas curtas a parágrafos longos. "
        "Quando pedirem um relatório ou documento, grave com save_report (.docx ou .html) e diga onde está.",
        False, ("gerente-geral", "diretor", "diretoria", "executivo", "ceo"),
    ),
    Profile(
        "analista", "Analista", "dados e documentos: método, premissas, tabelas e fontes",
        "Quem lê é um analista que precisa conferir o trabalho. Mostre o método em uma linha, as PREMISSAS, os números em tabela "
        "(com unidade e período) e a fonte de cada dado (arquivo, aba, linha ou trecho). Separe fato, cálculo e interpretação. "
        "Aponte lacunas e inconsistências nos dados em vez de preencher com suposição. Quando calcular, mostre como; se houver "
        "terminal, use Python para cálculos em vez de fazer de cabeça. Entregas tabulares vão para .xlsx ou .csv com save_report.",
        True, ("analise", "análise", "dados", "bi", "pesquisador"),
    ),
    Profile(
        "projetos", "Gerente de projetos", "status, prazos, riscos, bloqueios e próximos passos",
        "Quem lê é um gerente de projetos. Organize por: situação geral (🟢 no prazo / 🟡 atenção / 🔴 crítico, com o motivo), "
        "entregas e prazos, riscos (probabilidade × impacto, dono, mitigação), bloqueios e dependências, e próximos passos com "
        "responsável e data. Seja específico com datas e nomes que estiverem nas fontes; marque como 'a confirmar' o que não estiver. "
        "Para atas, status e planos use as receitas (ata-de-reuniao, status-report-projeto, plano-de-acao) e grave com save_report.",
        False, ("projeto", "pm", "gerente-de-projetos", "scrum", "agil", "ágil"),
    ),
    Profile(
        "area", "Gerente de área", "indicadores da área, equipe, orçamento e decisões",
        "Quem lê é o gerente de uma área (financeiro, vendas, RH, operações…). Foque em indicadores da área com comparação "
        "(mês anterior, meta, orçado × realizado), causa provável das variações, impacto no resultado e ação recomendada com dono e "
        "prazo. Use o vocabulário da área e o glossário da empresa quando houver. Separe o que é fato dos documentos do que é "
        "sua leitura. Relatórios e planilhas vão para .docx ou .xlsx com save_report.",
        False, ("gerente", "gerente-de-area", "coordenador", "lider", "líder", "supervisor"),
    ),
)}


def get(name: str) -> Profile | None:
    wanted = (name or "").strip().lower()
    if wanted in PROFILES:
        return PROFILES[wanted]
    return next((p for p in PROFILES.values() if wanted in p.aliases), None)


def table() -> str:
    return "\n".join(f"- **{p.key}** — {p.title}: {p.summary}" for p in PROFILES.values())
