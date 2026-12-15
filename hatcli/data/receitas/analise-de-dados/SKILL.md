---
name: analise-de-dados
description: 'Analisa planilhas e CSVs: valida a qualidade, resume, calcula indicadores e entrega tabelas com método, premissas e ressalvas.'
perfil:
- analista
- area
- gestor
---
# Análise de dados

1. Abra o arquivo e descreva o que há: colunas, tipos, linhas, período. Cheque qualidade: vazios, duplicados, valores impossíveis, formatos misturados. Relate antes de analisar.
2. Declare as **premissas** (filtros, tratamento de nulos, moeda, período). Se houver ambiguidade relevante, escolha a mais razoável e diga qual foi.
3. Calcule o que foi pedido. Com terminal, use Python (pandas se existir, senão a biblioteca padrão) e mostre o código só se pedirem; sempre confira totais (soma das partes = total).
4. Entregue: método em 1 linha, tabela com os resultados, 3 achados principais e limites da análise.
5. Salve as tabelas com `save_report` em `.xlsx` (uma aba por tabela) e o texto em `.docx` se pedirem relatório.
6. Nunca invente dados para fechar uma conta. Se não der para responder com os dados, diga o que falta.
