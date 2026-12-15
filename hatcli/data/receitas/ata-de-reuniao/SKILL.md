---
name: ata-de-reuniao
description: 'Transforma anotações ou transcrição de reunião em ata: participantes, decisões, ações com dono e prazo, e pendências.'
perfil:
- projetos
- gestor
- area
---
# Ata de reunião

1. Leia as anotações/transcrição inteiras. Identifique: data, participantes, assunto.
2. Monte a ata em Markdown:
   - **Cabeçalho**: assunto, data, participantes (e ausentes, se constar).
   - **Decisões**: lista numerada, cada uma em uma frase direta, sem "foi discutido".
   - **Ações**: tabela `| Ação | Responsável | Prazo | Status |`. Só inclua responsável e prazo que foram ditos; senão escreva "a definir".
   - **Pendências e dúvidas**: o que ficou em aberto.
   - **Próxima reunião**: se houver.
3. Não invente nomes, datas nem decisões. Quando a transcrição for ambígua, registre a dúvida em "Pendências".
4. Grave com `save_report` (`ata-AAAA-MM-DD.docx`) e mostre o resumo das ações no chat.
