"""Skills especializadas em PDI de Energia Elétrica (ANEEL).

Inclui skills para geração de relatórios de PDI e medições anti-glosa
(combate a perdas não técnicas / furto de energia).
"""

from __future__ import annotations

from ..tools import read_file, write_file, run_shell, grep_files
from .registry import skill_registry


# =============================================================================
# RELATÓRIOS DE PDI
# =============================================================================

def _gerar_relatorio_pdi(args: str) -> str:
    """Gera um relatório de PDI baseado nos dados informados.

    Formato esperado:
    nome_concessionaria||periodo||investimentos_capex||investimentos_opex||
    indicadores_dec||indicadores_fec||observacoes
    """
    partes = args.strip().split("||")
    if len(partes) < 3:
        return (
            "ERRO: Informe os dados no formato:\n"
            "nome_concessionaria||periodo||investimentos_capex||investimentos_opex||\n"
            "indicadores_dec||indicadores_fec||observacoes"
        )

    nome = partes[0].strip()
    periodo = partes[1].strip()
    capex = partes[2].strip() if len(partes) > 2 else "Não informado"
    opex = partes[3].strip() if len(partes) > 3 else "Não informado"
    dec = partes[4].strip() if len(partes) > 4 else "Não informado"
    fec = partes[5].strip() if len(partes) > 5 else "Não informado"
    obs = partes[6].strip() if len(partes) > 6 else "Nenhuma"

    relatorio = f"""================================================================================
                    RELATORIO DE PDI - PLANO DE DESENVOLVIMENTO
                    DE INSTALACOES DE ENERGIA ELETRICA
================================================================================

Concessionaria: {nome}
Periodo de referencia: {periodo}
Data de geracao: {__import__('datetime').datetime.now().strftime('%d/%m/%Y %H:%M')}
Base regulamentar: Resolucao ANEEL 414/2010 e 896/2020

--------------------------------------------------------------------------------
1. RESUMO EXECUTIVO
--------------------------------------------------------------------------------
Este relatorio apresenta o Plano de Desenvolvimento de Instalacoes (PDI)
da concessionaria {nome} para o periodo de {periodo}. O documento estabelece
os investimentos, obras e servicos necessarios para atender ao crescimento
da demanda, garantir a qualidade do suprimento e modernizar as instalacoes
do sistema eletrico, em conformidade com a regulamentacao da ANEEL.

--------------------------------------------------------------------------------
2. INDICADORES DE QUALIDADE
--------------------------------------------------------------------------------
DEC (Duracao Equivalente de Interrupcao por Unidade Consumidora): {dec} horas
FEC (Frequencia Equivalente de Interrupcao por Unidade Consumidora): {fec} interrupcoes

--------------------------------------------------------------------------------
3. PLANO DE INVESTIMENTOS
--------------------------------------------------------------------------------
CAPEX (Investimentos em Ativos): {capex}
OPEX (Despesas Operacionais): {opex}

--------------------------------------------------------------------------------
4. OBSERVACOES
--------------------------------------------------------------------------------
{obs}

--------------------------------------------------------------------------------
5. FLUXO DE APROVACAO (ANEEL)
--------------------------------------------------------------------------------
1. Elaboracao pelo planejamento da concessionaria
2. Revisao interna e validacao tecnica
3. Submissao a ANEEL pelo portal SAPI/CAD
4. Analise tecnica da ANEEL
5. Eventuais adequacoes e retificacoes
6. Aprovacao formal e publicacao
7. Execucao e prestacao de contas

================================================================================
                    FIM DO RELATORIO DE PDI
================================================================================"""

    return relatorio


def _gerar_relatorio_medicoes_anti_glosa(args: str) -> str:
    """Gera um relatorio de medições anti-glosa (combate a perdas não técnicas).

    Formato esperado:
    nome_concessionaria||periodo||total_clientes||clientes_inspecionados||
    glosas_identificadas||glosas_recuperadas||observacoes
    """
    partes = args.strip().split("||")
    if len(partes) < 3:
        return (
            "ERRO: Informe os dados no formato:\n"
            "nome_concessionaria||periodo||total_clientes||clientes_inspecionados||\n"
            "glosas_identificadas||glosas_recuperadas||observacoes"
        )

    nome = partes[0].strip()
    periodo = partes[1].strip()
    total_clientes = partes[2].strip() if len(partes) > 2 else "Não informado"
    inspecionados = partes[3].strip() if len(partes) > 3 else "Não informado"
    glosas_id = partes[4].strip() if len(partes) > 4 else "Não informado"
    glosas_rec = partes[5].strip() if len(partes) > 5 else "Não informado"
    obs = partes[6].strip() if len(partes) > 6 else "Nenhuma"

    # Calcular percentual se possível
    try:
        perc_inspecao = round((int(inspecionados) / int(total_clientes)) * 100, 2) if total_clientes.isdigit() and inspecionados.isdigit() else "N/D"
    except Exception:
        perc_inspecao = "N/D"

    try:
        perc_recuperacao = round((int(glosas_rec) / int(glosas_id)) * 100, 2) if glosas_id.isdigit() and glosas_rec.isdigit() else "N/D"
    except Exception:
        perc_recuperacao = "N/D"

    relatorio = f"""================================================================================
                    RELATORIO DE MEDICOES ANTI-GLOSA
                    COMBATE A PERDAS NAO TECNICAS / FURTO DE ENERGIA
================================================================================

Concessionaria: {nome}
Periodo de referencia: {periodo}
Data de geracao: {__import__('datetime').datetime.now().strftime('%d/%m/%Y %H:%M')}
Base regulamentar: Resolucao ANEEL 414/2010 e 896/2020

--------------------------------------------------------------------------------
1. RESUMO EXECUTIVO
--------------------------------------------------------------------------------
Este relatorio apresenta as medicões anti-glosa realizadas pela concessionaria
{nome} durante o periodo de {periodo}. As medições anti-glosa visam identificar,
quantificar e recuperar perdas não técnicas (furto de energia, ligações
clandestinas, medição defeituosa, entre outras), conforme regulamentação da
ANEEL para redução de perdas não técnicas.

--------------------------------------------------------------------------------
2. INDICADORES DE INSPEÇÃO
--------------------------------------------------------------------------------
Total de clientes: {total_clientes}
Clientes inspecionados: {inspecionados}
Percentual de inspeção: {perc_inspecao}%

--------------------------------------------------------------------------------
3. GLOSAS IDENTIFICADAS E RECUPERADAS
--------------------------------------------------------------------------------
Glosas identificadas: {glosas_id}
Glosas recuperadas: {glosas_rec}
Percentual de recuperação: {perc_recuperacao}%

--------------------------------------------------------------------------------
4. OBSERVACOES
--------------------------------------------------------------------------------
{obs}

--------------------------------------------------------------------------------
5. METODOLOGIA ANTI-GLOSA (RECOMENDACOES)
--------------------------------------------------------------------------------
- Utilizar análise de perfil de consumo para identificar desvios
- Realizar inspeções presenciais em clientes com suspeita de irregularidade
- Verificar medição (relógios, transformadores de corrente, PTs)
- Cruzar dados de faturamento com consumo histórico
- Utilizar sistemas de detecção de anomalias (IA/ML)
- Manter evidências fotográficas e de medição para glosas
- Acompanhar recuperação financeira das glosas identificadas

--------------------------------------------------------------------------------
6. FLUXO DE REGULAMENTACAO ANEEL
--------------------------------------------------------------------------------
1. Identificação de perdas não técnicas
2. Notificação ao cliente
3. Vistoria e medição técnica
4. Lavratura de auto de infração (se aplicável)
5. Regularização da situação
6. Recuperação financeira
7. Prestação de contas à ANEEL

================================================================================
                    FIM DO RELATORIO ANTI-GLOSA
================================================================================"""

    return relatorio


def _analisar_glosa(args: str) -> str:
    """Analisa um caso específico de glosa e sugere ações."""
    descricao = args.strip()
    if not descricao:
        return "ERRO: Informe a descrição do caso de glosa para análise."

    return f"""================================================================================
                    ANALISE DE CASO DE GLOSA
================================================================================

Caso informado: {descricao}

Analise preliminar:
1. Tipo de suspeita: a ser confirmado por vistoria tecnica
2. Ações recomendadas:
   - Agendar inspeção no local
   - Verificar medidores e equipamentos de medição
   - Coletar histórico de consumo (últimos 12 meses)
   - Comparar com perfil de clientes similares
   - Lavrar auto de infração se irregularidade confirmada
   - Notificar o cliente para regularização
3. Documentação necessária:
   - Fotos do local e medidores
   - Relatório de vistoria técnica
   - Comprovantes de consumo anterior
   - Termo de regularização (assinado pelo cliente)

Base regulamentar: Resolução ANEEL 414/2010 e 896/2020

================================================================================
"""

    return ""


def _gerar_plano_reducao_perdas(args: str) -> str:
    """Gera um plano de redução de perdas (técnicas e não técnicas)."""
    nome = args.strip() or "concessionaria"

    return f"""================================================================================
                    PLANO DE REDUCAO DE PERDAS
                    CONCESSIONARIA: {nome}
================================================================================

1. PERDAS TECNICAS
   - Overload em transformadores e linhas
   - Baixo fator de potência
   - Idade da rede e equipamentos obsoletos
   - Ações: balanceamento de carga, instalação de bancos de capacitores,
     substituição de transformadores, modernização da rede

2. PERDAS NAO TECNICAS (GLOSA)
   - Ligações clandestinas
   - Fraude em medição (adulteração de relógios)
   - Leitura incorreta ou estimativa inadequada
   - Ações: medições anti-glosa, inspeções regulares, modernização de
     medição (smart meters), sistemas de detecção de anomalias

3. METAS SUGERIDAS
   - Redução de perdas totais em X% ao ano
   - Aumento da cobertura de inspeção anti-glosa
   - Redução do DEC e FEC conforme metas ANEEL
   - Recuperação de Y% do valor das glosas identificadas

4. CRONOGRAMA SUGERIDO
   - Trimestre 1: Diagnóstico e mapeamento de perdas
   - Trimestre 2: Implantação de ações corretivas
   - Trimestre 3: Monitoramento e medição de resultados
   - Trimestre 4: Ajustes e prestação de contas à ANEEL

================================================================================
"""


# =============================================================================
# REGISTRO DAS SKILLS
# =============================================================================

skill_registry.register(
    "pdi_gerar_relatorio",
    "Gera um relatório de PDI (Plano de Desenvolvimento de Instalações) da ANEEL.",
    _gerar_relatorio_pdi,
)

skill_registry.register(
    "pdi_gerar_relatorio_anti_glosa",
    "Gera um relatório de medições anti-glosa (combate a perdas não técnicas).",
    _gerar_relatorio_medicoes_anti_glosa,
)

skill_registry.register(
    "pdi_analisar_glosa",
    "Analisa um caso específico de glosa e sugere ações corretivas.",
    _analisar_glosa,
)

skill_registry.register(
    "pdi_plano_reducao_perdas",
    "Gera um plano de redução de perdas técnicas e não técnicas.",
    _gerar_plano_reducao_perdas,
)
