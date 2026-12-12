# Contribuindo com a hatcli

Obrigado por se interessar em contribuir! Este é um guia rápido.

## Como contribuir

1. Faça um fork do repositório
2. Crie uma branch: `git checkout -b minha-feature`
3. Faça suas mudanças
4. Commit: `git commit -m "feat: descrição da mudança"`
5. Push: `git push origin minha-feature`
6. Abra um Pull Request

## Padrões de commit

Usamos commits no estilo [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` nova funcionalidade
- `fix:` correção de bug
- `docs:` documentação
- `style:` formatação (não afeta o código)
- `refactor:` refatoração de código
- `test:` adição de testes
- `chore:` tarefas de manutenção

## Estrutura

- `hatcli/` — código-fonte principal
- `skills_custom/` — skills de exemplo
- `agents_custom/` — agentes de exemplo

## Novas skills

Crie um arquivo em `skills_custom/` e registre com `skill_registry.register()`.

## Novos agentes

Crie um arquivo em `agents_custom/` e registre com `agent_registry.register()`.

## Testes

Execute `hatcli doctor` para verificar se tudo está funcionando antes de enviar seu PR.
