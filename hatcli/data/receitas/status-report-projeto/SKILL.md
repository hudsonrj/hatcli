---
name: status-report-projeto
description: Monta o relatório de status de um projeto (semáforo, entregas, riscos, bloqueios, próximos passos) a partir de arquivos, planilhas e anotações.
perfil:
- projetos
- gestor
- area
---
# Status report de projeto

1. Levante as fontes: cronograma, planilhas, atas, e-mails, tickets. Leia o que existir e diga o que não encontrou.
2. Estruture assim:
   - **Situação geral**: 🟢 no prazo / 🟡 atenção / 🔴 crítico, com o MOTIVO em uma frase.
   - **Entregas**: tabela `| Entrega | Responsável | Prazo | Status | Observação |`.
   - **Riscos e bloqueios**: cada um com impacto, dono e ação.
   - **Marcos do período** e **Próximos passos** (responsável + data).
   - **Pedidos de decisão** para a gestão, se houver.
3. Calcule atrasos pela data de hoje e pelos prazos que constam nas fontes; mostre a conta. Dado que falta vira "a confirmar".
4. Grave com `save_report` em `.docx` ou `.html` (`status-AAAA-MM-DD`). Se a pessoa quiser a tabela de entregas em planilha, grave também `.xlsx`.
