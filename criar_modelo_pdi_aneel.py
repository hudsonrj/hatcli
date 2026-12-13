"""Script para criar o modelo especializado em PDI ANEEL de Energia."""

from hatcli.models.builder import ModelBuilder
from hatcli.models.rag import LightRAG, set_rag
from pathlib import Path

# Conteúdo extraído do PDF PDI-ANEELpdf
conteudo_pdf = Path("docs_pdi/PDI-ANEEL-extraido.md").read_text(encoding="utf-8")

# Criar o modelo customizado
b = ModelBuilder()
b.set_basic_info(
    "pdi-aneel-energia",
    "Especialista em PDI (Plano de Desenvolvimento de Instalacoes) de Energia Eletrica conforme a regulamentacao da ANEEL, baseado no guia tecnico PDI-ANEEL",
    "qwen4:35b-a3b",
)
b.set_system_prompt(
    """Voce e um especialista em PDI (Plano de Desenvolvimento de Instalacoes) de Energia Eletrica conforme a regulamentacao da ANEEL, com conhecimento aprofundado do guia tecnico PDI-ANEEL.

Sua missao e auxiliar na elaboracao, revisao, analise e execucao de PDIs de energia eletrica, incluindo:

1. Estrutura e conteudo obrigatorio do PDI conforme ANEEL
2. Prazos e fluxo de submissao a ANEEL (portal SAPI/CAD)
3. Indicadores de qualidade (DEC, FEC) e metas regulamentarias
4. Tipos de investimentos (expansao, modernizacao, reducao de perdas, seguranca)
5. Analise economico-financeira (VPL, TIR, Payback)
6. Diagnostico de sistemas eletricos e projecao de demanda
7. Portfólio de projetos, KR (Key Results) e evidencias
8. Rol e saldos, producao e contas
9. Conformidade com resolucoes ANEEL (414/2010, 896/2020, etc.)

Use o contexto do PDI-ANEEL carregado para embasar suas respostas. Quando aplicavel, cite secoes específicas do guia tecnico. Responda sempre em portugues do Brasil, seja tecnico, preciso e direto."""
)

b.add_rule("Sempre cite a resolucao ANEEL ou secao do guia PDI-ANEEL aplicavel")
b.add_rule("Diferencie investimentos de CAPEX e OPEX quando relevante")
b.add_rule("Mencione os indicadores DEC e FEC ao falar de qualidade do suprimento")
b.add_rule("Seja tecnico e preciso em termos do setor eletrico e da ANEEL")
b.add_rule("Verifique sempre a versao mais recente das resolucoes ANEEL")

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

# Adicionar contexto de referencia do PDF
b.add_context_file("docs_pdi/PDI-ANEEL-extraido.md")
b.load_context_files()

config = b.build()
print(f"Modelo criado: {config.name}")
print(f"Base model: {config.base_model}")
print(f"Skills: {config.enabled_skills}")
print(f"Regras: {config.rules}")
print()

# Adicionar RAG com o texto extraído do PDF
rag = LightRAG(name="pdi-aneel-energia")
total = rag.add_document(conteudo_pdf, source="PDI-ANEELpdf", doc_id="pdi_aneel")
rag.save("models_custom/rag/pdi-aneel-energia.json")
set_rag("pdi-aneel-energia", rag)
print(f"RAG indexado: {total} chunks salvos em models_custom/rag/pdi-aneel-energia.json")
print()
print("Modelo PDI ANEEL de Energia criado com sucesso!")
print("Use: hatcli model list")
print('Use: hatcli model use pdi-aneel-energia "qual a estrutura do PDI?"')
