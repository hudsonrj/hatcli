---
name: relatorio-gerencial
description: 'Produz o relatório gerencial de uma área: indicadores, variações contra meta e período anterior, causas prováveis e ações recomendadas.'
perfil:
- area
- gestor
- analista
---
# Relatório gerencial de área

1. Colete os dados do período (planilhas, relatórios, documentos da área) e confirme o período e a unidade de cada número.
2. Estruture:
   - **Resumo** (3 linhas): como foi o período e o que exige atenção.
   - **Indicadores**: tabela `| Indicador | Realizado | Meta/Orçado | Anterior | Variação |`. Calcule as variações e mostre a fórmula na primeira vez.
   - **Destaques e desvios**: causa provável de cada desvio relevante (diga o que é fato dos dados e o que é hipótese).
   - **Ações recomendadas**: dono e prazo sugeridos.
   - **Anexos**: premissas e fontes `[arquivo]`.
3. Se houver terminal, faça os cálculos com Python para evitar erro de conta. Aponte dados inconsistentes em vez de corrigi-los em silêncio.
4. Grave com `save_report` (`.docx` para leitura, `.xlsx` para os números).
