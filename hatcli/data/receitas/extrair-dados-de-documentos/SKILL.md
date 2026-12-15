---
name: extrair-dados-de-documentos
description: Extrai campos estruturados (valores, datas, partes, números) de vários documentos e entrega uma planilha com a origem de cada dado.
perfil:
- analista
- area
---
# Extrair dados de documentos

1. Defina os campos com a pessoa (ex.: fornecedor, CNPJ, valor, vencimento). Se ela já deu, use exatamente esses nomes.
2. Para cada documento, leia e preencha os campos. Anote a origem `[arquivo, trecho]` e a confiança (alta/média/baixa).
3. O que não estiver no documento fica como **"não encontrado"**: nunca preencha por suposição. Não normalize valores sem avisar (guarde o texto original se houver dúvida).
4. Entregue uma tabela `| Arquivo | campo1 | campo2 | … | Confiança | Observação |` e salve com `save_report` em `.xlsx` ou `.csv`.
5. Liste no fim os documentos com confiança baixa ou campos ausentes, para revisão humana.
6. Para muitos arquivos, trabalhe em lotes e mantenha o mesmo esquema em todos.
