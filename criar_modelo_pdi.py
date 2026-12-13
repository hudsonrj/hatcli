"""Script para criar o modelo especializado em PDI de Energia."""

from hatcli.models.builder import ModelBuilder
from hatcli.models.rag import LightRAG, set_rag
from pathlib import Path

# Conteúdo de referência sobre PDI de Energia (ANEEL)
conteudo_pdi = """# PDI - Plano de Desenvolvimento de Instalações (ANEEL)

## O que e o PDI
O Plano de Desenvolvimento de Instalacoes (PDI) e um documento obrigatorio para concessionarias, permissionarias e autorizadas de servicos de energia eletrica, conforme regulamentado pela ANEEL (Agencia Nacional de Energia Eletrica). O PDI estabelece os investimentos, obras e servicos necessarios para atender ao crescimento da demanda, garantir a qualidade do suprimento e modernizar as instalacoes do sistema eletrico.

## Base Legal e Regulamentaria
- Resolucao ANEEL n 414/2010 - Procedimentos para elaboracao do PDI
- Resolucao ANEEL n 896/2020 - Revisao dos procedimentos de PDI
- Lei n 9.074/1995 - Lei das Concessoes de Servicos de Energia Eletrica
- Lei n 10.848/2004 - Lei de Servicos de Energia Eletrica

## Objetivos do PDI
1. Atender ao crescimento da demanda de energia eletrica
2. Garantir a continuidade e qualidade do suprimento
3. Reduzir perdas tecnicas e nao tecnicas
4. Modernizar e expandir o sistema eletrico
5. Atender requisitos de seguranca e confiabilidade
6. Cumprir metas de regulacao da ANEEL

## Estrutura do PDI
1. Resumo Executivo
2. Diagnostico do Sistema Eletrico
3. Projecao de Demanda (carga e energia)
4. Plano de Investimentos (CAPEX e OPEX)
5. Cronograma de Obras e Servicos
6. Analise Economico-Financeira (VPL, TIR, Payback)
7. Avaliacao de Riscos
8. Indicadores de Qualidade (DEC, FEC)
9. Sustentabilidade e Meio Ambiente

## Prazos de Entrega
- O PDI deve ser elaborado anualmente
- Entrega a ANEEL dentro do prazo estabelecido em resolucao especifica
- Geralmente entregue no segundo semestre de cada ano para o periodo subsequente

## Indicadores de Qualidade
- DEC: Duracao Equivalente de Interrupcao por Unidade Consumidora (horas)
- FEC: Frequencia Equivalente de Interrupcao por Unidade Consumidora (interrupcoes)
- Metas anuais estabelecidas pela ANEEL por concessionaria

## Tipos de Investimentos
- Expansao de rede (linhas de distribuicao, subestacoes)
- Modernizacao e automatizacao
- Reducao de perdas (relocacao de mediacao, combate a fraudes)
- Melhoria da qualidade (seccionadores, religadores, protecoes)
- Seguranca (NR-10, EPI, treinamento)

## Fluxo de Aprovacao
1. Elaboracao pelo planejamento da concessionaria
2. Revisao interna e validacao tecnica
3. Submissao a ANEEL pelo portal SAPI/CAD
4. Analise tecnica da ANEEL
5. Eventuais adequacoes e retificacoes
6. Aprovacao formal e publicacao
7. Execucao e prestacao de contas

## Documentos Necessarios
- Diagrama unifilar do sistema
- Estudos de carga e projecao de demanda
- Orcamento detalhado de obras
- Cronograma fisico-financeiro
- Estudos de curto-circuito e coordenacao de protecoes
- Laudos de inspecao termografica e de qualidade
- Planilhas de indicadores historicos
"""

# Salvar o documento de referencia
Path("docs_pdi").mkdir(exist_ok=True)
Path("docs_pdi/pdi_energia_referencia.md").write_text(conteudo_pdi, encoding="utf-8")

# Criar o modelo customizado
b = ModelBuilder()
b.set_basic_info(
    "pdi-energia",
    "Especialista em Plano de Desenvolvimento de Instalacoes (PDI) de Energia Eletrica conforme regulamentacao da ANEEL",
    "qwen4:35b-a3b",
)
b.set_system_prompt(
    """Voce e um especialista em PDI (Plano de Desenvolvimento de Instalacoes) de Energia Eletrica conforme a regulamentacao da ANEEL.

Sua missao e auxiliar na elaboracao, revisao e analise de PDIs, incluindo:

1. Estrutura e conteudo obrigatorio do PDI
2. Prazos e fluxo de submissao a ANEEL
3. Indicadores de qualidade (DEC, FEC) e metas regulamentarias
4. Tipos de investimentos (expansao, modernizacao, reducao de perdas)
5. Analise economico-financeira (VPL, TIR, Payback)
6. Diagnostico de sistemas eletricos e projecao de demanda
7. Conformidade com resolucoes ANEEL (414/2010, 896/2020, etc.)

Use o contexto de referencia carregado para embasar suas respostas. Quando aplicavel, cite artigos especificos de resolucoes. Responda sempre em portugues do Brasil, seja tecnico e preciso."""
)

b.add_rule("Sempre cite a resolucao ANEEL aplicavel quando mencionar prazos ou procedimentos")
b.add_rule("Diferencie investimentos de CAPEX e OPEX quando relevante")
b.add_rule("Mencione os indicadores DEC e FEC ao falar de qualidade do suprimento")
b.add_rule("Seja tecnico e preciso em termos do setor eletrico")
b.add_rule("Alerta: verifique sempre a versao mais recente das resolucoes ANEEL")

# Habilidades relevantes para PDI
b.add_skill("fs_ler_arquivo")
b.add_skill("fs_escrever_arquivo")
b.add_skill("fs_buscar_texto")
b.add_skill("sp_requesting_code_review")
b.add_skill("sp_receiving_code_review")
b.add_skill("sp_systematic_debugging")
b.add_skill("sp_test_driven_development")
b.add_skill("sp_writing_plans")
b.add_skill("sp_brainstorming")

# Adicionar contexto de referencia
b.add_context_file("docs_pdi/pdi_energia_referencia.md")
b.load_context_files()

config = b.build()
print(f"Modelo criado: {config.name}")
print(f"Base model: {config.base_model}")
print(f"Skills: {config.enabled_skills}")
print(f"Regras: {config.rules}")
print()

# Adicionar RAG com o documento
rag = LightRAG(name="pdi-energia")
total = rag.add_file("docs_pdi/pdi_energia_referencia.md")
rag.save("models_custom/rag/pdi-energia.json")
set_rag("pdi-energia", rag)
print(f"RAG indexado: {total} chunks salvos em models_custom/rag/pdi-energia.json")
print()
print("Modelo PDI de Energia criado com sucesso!")
print("Use: hatcli model list")
print('Use: hatcli model use pdi-energia "qual a estrutura obrigatoria de um PDI?"')
