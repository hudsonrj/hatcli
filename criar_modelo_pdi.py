"""Cria os dois especialistas em PDI ANEEL a partir dos documentos em docs_pdi/.

Grava em ~/.hatcli/models/ (ou $HATCLI_HOME), com prioridade sobre os do pacote.
"""

from hatcli.models.builder import ModelBuilder
from hatcli.models.rag import LightRAG, set_rag

PROMPT = """Você é especialista em PDI ANEEL: Pesquisa, Desenvolvimento e Inovação das empresas
de energia elétrica (Lei 9.991/2000, PROPDI e PEQuI). Ajude a planejar, acompanhar e prestar
contas do portfólio. Responda em português do Brasil, de forma direta e técnica."""

RULES = [
    "Para obrigação, AMPERE, Pr e VR use as skills pdi_obrigacao e pdi_ampere; não calcule de cabeça",
    "Baseie-se nos documentos carregados e cite a página ou seção; se não estiver neles, diga que não sabe",
    "Não invente resolução, artigo, meta ou prazo",
    "Avise quando o ponto estiver marcado como pendente ou não revalidado na norma",
]

SKILLS = ["pdi_obrigacao", "pdi_ampere", "pdi_gerar_relatorio",
          "pdi_gerar_relatorio_anti_glosa", "pdi_analisar_glosa"]

MODELS = [
    ("pdi-aneel-energia", "PDI ANEEL (P&D e inovação): guia completo de portfólio a prestação de contas",
     "docs_pdi/PDI-ANEEL-extraido.md"),
    ("pdi-energia", "PDI ANEEL (P&D e inovação): referência rápida",
     "docs_pdi/pdi_energia_referencia.md"),
]

for name, description, document in MODELS:
    builder = ModelBuilder().set_basic_info(name, description, "qwen4:35b-a3b")
    builder.set_system_prompt(PROMPT).add_rules(RULES).add_skills(SKILLS)
    builder.add_context_file(document).load_context_files()
    builder.build()
    rag = LightRAG(name=name)
    total = rag.add_file(document)
    set_rag(name, rag)
    print(f"{name}: {total} trechos indexados")
