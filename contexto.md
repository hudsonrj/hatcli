# hatcli - Contexto Completo do Projeto

> Documento de contexto para continuidade do desenvolvimento com outras IAs (ex: Claude).
> Atualizado em: 13/12/2026

---

## 1. Visão Geral

A **hatcli** é uma ferramenta de programação própria, inspirada no melhor do OpenCode, Codex CLI e Claude Code. É uma CLI de programação com suporte nativo a:

- **Interface visual (TUI)** no estilo OpenCode (usando Textual)
- **Skills** (ferramentas especializadas executáveis pelo LLM)
- **Agentes** (assistentes especializados com system_prompt próprio)
- **Modelos Customizados** (especialistas por tópico com RAG)
- **RAG** (Retrieval-Augmented Generation leve, sem dependências externas)
- **Validação de segurança** (bloqueio de comandos perigosos)
- **Contexto de arquivos** (`@arquivo`)
- **Memória de sessão**
- **Múltiplos provedores de LLM** (OpenAI, Anthropic, Ollama, api.hatkg.com)

O projeto está versionado no GitHub: https://github.com/hudsonrj/hatcli.git

---

## 2. Estado atual (v0.2.0, reescrita de 13/12/2026)

```
bin/hatcli.js        lançador npm/npx (cria o ambiente Python em ~/.hatcli/runtime)
hatcli/
  cli.py             comandos (Typer)
  engine.py          motor único de conversa (TUI, chat e CLI)
  commands.py        comandos "/" compartilhados
  chat.py            chat em modo texto
  tui/               interface visual (app.py, widgets.py, screens.py, app.tcss)
  *_provider.py      Ollama/hatkg, OpenAI e Anthropic, com streaming
  security.py        lista de bloqueio e autorização do usuário
  paths.py, config.py  ~/.hatcli e confiança por pasta
  data/models/       especialistas que vêm no pacote (com índices RAG)
  skills/, agents/, models/
tests/               pytest (núcleo, provedores, TUI)
```

- Uso e instalação: ver README.md.
- Ferramentas nativas: run_shell, read_file, write_file, edit_file, list_files, grep_files.
- Skills só vão ao modelo se o especialista as habilitar (ou HATCLI_SKILL_TOOLS=all).
- Dados do usuário ficam em ~/.hatcli; `.env` e plugins de projeto exigem `hatcli trust`.

### Pendências
- Publicar no npm (`npm publish`).
- PDI é Pesquisa, Desenvolvimento e Inovação (Lei 9.991/2000). Skills e especialistas seguem o
  guia em docs_pdi, que não revalidou as normas: falta conferência por alguém da área.
- A chave antiga da api.hatkg.com está no histórico público do git (commit bf69655): trocar no servidor.
- Windows e macOS não foram testados.

---

## 7. Configuração do .env (atual)

```ini
DEFAULT_PROVIDER=ollama
DEFAULT_MODEL=llama3.2:1b
OLLAMA_BASE_URL=https://api.hatkg.com
OLLAMA_MODEL=llama3.2:1b
HATCLI_API_KEY=<sua-chave: guardada no .env, fora do git>
MAX_TOKENS=4096
TEMPERATURE=0.7
```

Para usar o modelo 35B (mais capaz, mais lento):
```ini
DEFAULT_MODEL=qwen4:35b-a3b
OLLAMA_MODEL=qwen4:35b-a3b
```

---

## 8. Repositório e Comandos de Git

**Repositório:** https://github.com/hudsonrj/hatcli.git

```bash
# Clonar
git clone https://github.com/hudsonrj/hatcli.git

# Ver status
git status

# Últimos commits
git log --oneline -5

# Ramificação atual
git branch -a
```

Últimos commits principais:
- `4bf4235` — feat: Modelo PDI ANEEL de Energia com RAG e skills especializadas
- `33f48c3` — feat: Modelo PDI ANEEL de Energia com skills especializadas
- `b68d7ab` — feat: documentação completa dos Modelos Customizados, RAG e Skills Avançadas
- `0ffaa28` — feat: scripts de instalação universal (Linux, Mac, Windows)
- `f9f3f00` — feat: TUI como padrão ao executar hatcli sem argumentos
- `ea7f0c8` — feat: provedor padrão agora é api.hatkg.com
- `9a311d8` — feat: interface visual TUI profissional no estilo OpenCode

---

## 9. Observações Importantes

1. **Chave de API**: A chave `<sua-chave: guardada no .env, fora do git>` está configurada no `.env` para a api.hatkg.com. Não commitar o `.env` (está no `.gitignore`).

2. **Modelo 35B timeout**: O `qwen4:35b-a3b` pode exceder o timeout de 180s em hardware limitado. Para testes rápidos, use `llama3.2:1b`.

3. **PDF PDI-ANEEL**: O arquivo `PDI-ANEELpdf` (33 páginas) está na raiz do repositório do hatkg. O texto extraído está em `docs_pdi/PDI-ANEEL-extraido.md` (54.645 caracteres, 20 chunks RAG).

4. **TUI como padrão**: Executar `hatcli` sem argumentos abre a interface visual Textual. Para usar comandos CLI, informe o comando explicitamente (ex: `hatcli ask`, `hatcli model list`).

---

## 10. Próximos passos

Ler este arquivo e o README.md, instalar com `pip install -e ".[dev]"` e rodar `pytest`.
