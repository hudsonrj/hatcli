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

## 2. Estrutura de Pastas

```
/data/hatcli/
├── .env                          # Configuração ativa (chaves, provedor, modelo) - NÃO versionar
├── .env.example                  # Exemplo de configuração
├── .gitignore
├── CONTRIBUTING.md
├── LICENSE                       # MIT
├── contexto.md                   # Este arquivo
├── install.sh                    # Instalador Linux/macOS (curl | bash)
├── install.ps1                   # Instalador Windows PowerShell (iwr | iex)
├── pyproject.toml                # Pacote instalável (pip install -e .)
├── README.md                     # Documentação para usuários
│
├── hatcli/                       # Código-fonte principal
│   ├── __init__.py               # Versão: 0.1.0
│   ├── cli.py                    # Ponto de entrada (Typer). TUI é padrão (sem argumentos)
│   ├── config.py                 # Leitura de .env e variáveis de ambiente (HatConfig)
│   ├── provider.py               # Interface base + fábrica de provedores LLM
│   ├── openai_provider.py        # OpenAI e compatíveis (Groq, Together, etc.)
│   ├── anthropic_provider.py     # Claude (Anthropic)
│   ├── ollama_provider.py        # Ollama local e api.hatkg.com (com Auth Bearer)
│   ├── tools.py                  # 5 ferramentas nativas + execução
│   ├── chat.py                   # Motor de conversa + loop interativo (CLI)
│   ├── security.py               # Validação de comandos perigosos (SecurityPolicy)
│   ├── context.py                # Processamento de @arquivo (inject_context)
│   ├── plugins.py                # Carregamento dinâmico de skills/agentes de pastas externas
│   ├── session.py                # Memória de sessão (arquivos JSON em .hatcli/sessions/)
│   │
│   ├── tui/                      # Interface visual (Textual)
│   │   ├── __init__.py
│   │   └── app.py                # HatTUIApp - sidebar, chat, streaming, painel de ferramentas
│   │
│   ├── skills/                   # Sistema de skills
│   │   ├── __init__.py           # Exporta Skill, SkillResult, SkillRegistry, skill_registry
│   │   ├── base.py               # Classe Skill e SkillResult
│   │   ├── registry.py           # SkillRegistry + instância global skill_registry
│   │   ├── builtin.py            # 7 skills built-in (ola, contar_palavras, inverter, maiusculo, calcular, data_hora, listar_diretorio)
│   │   ├── git_skills.py         # 6 skills de Git (git_status, git_log, git_diff, git_branch, git_commit)
│   │   ├── fundskills.py         # 12 FundSkills (fs_* - ler/escrever arquivos, executar comandos, buscar texto, criar projeto, etc.)
│   │   ├── superpowers.py        # 15 skills Superpowers (sp_* - brainstorming, writing-plans, TDD, systematic-debugging, code review, git worktrees, etc.)
│   │   ├── skill_creator.py      # 6 skills do Skill Creator (criar, testar, avaliar, melhorar skills dinamicamente)
│   │   └── pdi_energia_skills.py # 4 skills PDI Energia (pdi_gerar_relatorio, pdi_gerar_relatorio_anti_glosa, pdi_analisar_glosa, pdi_plano_reducao_perdas)
│   │
│   ├── agents/                   # Sistema de agentes
│   │   ├── __init__.py           # Exporta Agent, AgentResult, AgentRegistry, agent_registry
│   │   ├── base.py               # Classe Agent e AgentResult
│   │   ├── registry.py           # AgentRegistry + instância global agent_registry
│   │   └── builtin.py            # 6 agentes built-in (geral, coder, pesquisador, revisor, arquiteto, testador)
│   │
│   └── models/                   # Sistema de Modelos Customizados
│       ├── __init__.py           # Exporta CustomModel, ModelConfig, ModelRegistry, model_registry
│       ├── base.py               # ModelConfig e CustomModel
│       ├── registry.py           # ModelRegistry + instância global model_registry + RAG_DIR
│       ├── builder.py            # ModelBuilder (constrói modelos passo a passo)
│       └── rag.py                # LightRAG (RAG leve baseado em chunking + similaridade de texto)
│
├── models_custom/                # Modelos customizados salvos (JSON)
│   ├── pdi-energia.json
│   ├── revisor-python.json
│   ├── especialista-docker.json
│   └── rag/
│       ├── pdi-energia.json
│       ├── revisor-python.json
│       ├── especialista-docker.json
│       └── pdi-aneel-energia.json
│
├── skills_custom/                # Pasta para skills customizadas do usuário
├── agents_custom/                # Pasta para agentes customizados do usuário
├── docs_pdi/                     # Documentos de referência para PDI
│   ├── pdi_energia_referencia.md
│   └── PDI-ANEEL-extraido.md     # Texto extraído do PDF PDI-ANEELpdf (33 páginas)
│
├── example_docs/                 # Documentos de exemplo para RAG
│   ├── python_best_practices.md
│   └── docker_guide.md
│
├── PDI-ANEELpdf                  # PDF original (33 páginas, guia técnico da ANEEL)
├── criar_modelo_pdi.py           # Script para criar modelo pdi-energia
└── criar_modelo_pdi_aneel.py     # Script para criar modelo pdi-aneel-energia
```

---

## 3. Funcionalidades Implementadas

### 3.1 Provedores de LLM (4 suportados)

| Provedor | Variável de API | Modelo padrão | Base URL |
|----------|----------------|---------------|----------|
| OpenAI | `OPENAI_API_KEY` | gpt-4o-mini | https://api.openai.com/v1 |
| Anthropic | `ANTHROPIC_API_KEY` | claude-3-haiku-20240307 | https://api.anthropic.com/v1 |
| Ollama (local) | não precisa | llama3.2:1b | http://localhost:11434 |
| **api.hatkg.com** (padrão) | `HATCLI_API_KEY` ou `OLLAMA_KEY` | llama3.2:1b | https://api.hatkg.com |

O provedor padrão configurado no `.env` é **ollama** apontando para `https://api.hatkg.com` com a chave `f4b8e3f31e3dbad2a792ac39bb946368f3620cfdbcd4eb4787c624eb123a402c`.

Modelos disponíveis na hatkg.com:
- `llama3.2:1b` — rápido, texto e ferramentas
- `qwen4:35b-a3b` — 35B, texto, ferramentas, imagens, raciocínio (thinking)
- `qwen4:35b-a3b-maxctx` — contexto 1M tokens
- `qwen4:35b-a3b-maxctx-omb-64k` — versão otimizada

### 3.2 Ferramentas Nativas (5)

Executáveis pelo LLM via function calling:
- `run_shell` — executa comando de shell (com validação de segurança)
- `read_file` — lê arquivo de texto
- `write_file` — escreve arquivo de texto
- `list_files` — lista arquivos (padrão glob)
- `grep_files` — busca padrão de texto em arquivos

### 3.3 Skills (32 registradas)

| Categoria | Skills |
|-----------|--------|
| Built-in (7) | ola, contar_palavras, inverter, maiusculo, calcular, data_hora, listar_diretorio |
| Git (6) | git_status, git_log, git_diff, git_branch, git_commit |
| FundSkills (12) | fs_ler_arquivo, fs_escrever_arquivo, fs_executar_comando, fs_buscar_texto, fs_criar_projeto, fs_calcular, fs_data_hora, fs_listar_diretorio, fs_ola, fs_inverter, fs_maiusculo, fs_contar_palavras |
| Superpowers (15) | sp_brainstorming, sp_writing_plans, sp_executing_plans, sp_subagent_driven_development, sp_dispatching_parallel_agents, sp_test_driven_development, sp_systematic_debugging, sp_verification_before_completion, sp_requesting_code_review, sp_receiving_code_review, sp_using_git_worktrees, sp_finishing_a_development_branch, sp_using_superpowers, sp_writing_skills, sp_diagnosing_superpowers |
| Skill Creator (6) | skill_creator, skill_creator_interview, skill_creator_write, skill_creator_test, skill_creator_evaluate, skill_creator_improve, skill_creator_list |
| PDI Energia (4) | pdi_gerar_relatorio, pdi_gerar_relatorio_anti_glosa, pdi_analisar_glosa, pdi_plano_reducao_perdas |

### 3.4 Agentes (6 registrados)

| Agente | Descrição |
|--------|-----------|
| geral | Assistente de propósito geral |
| coder | Programador sênior (escreve/refatora código) |
| pesquisador | Pesquisa e resumos |
| revisor | Revisa código (bugs, segurança, code smells) |
| arquiteto | Arquitetura de software e design de sistemas |
| testador | Qualidade de software e criação de testes |

### 3.5 Modelos Customizados (3 criados)

| Nome | Modelo Base | Especialidade | RAG |
|------|-------------|---------------|-----|
| `revisor-python` | qwen4:35b-a3b | Revisão de código Python (PEP 8, segurança, testes) | ✓ |
| `especialista-docker` | llama3.2:1b | Docker, containers e orquestração | ✓ |
| `pdi-aneel-energia` | qwen4:35b-a3b | PDI de Energia Elétrica conforme ANEEL (baseado no PDF PDI-ANEELpdf) | ✓ |

### 3.6 RAG (Retrieval-Augmented Generation)

Implementação leve em `hatcli/models/rag.py`:
- Chunking de documentos com sobreposição
- Busca por similaridade simples (overlap de termos + TF-IDF aproximado)
- Não requer embeddings externos (funciona offline)
- Persistência em disco (JSON em `models_custom/rag/`)
- Carregamento automático ao usar um modelo customizado

### 3.7 Interface Visual (TUI)

`hatcli tui` (também é o padrão ao executar `hatcli` sem argumentos):
- Sidebar com navegação por sessões, skills e agentes
- Área principal de chat com histórico e streaming
- Painel de ferramentas (acompanha execuções em tempo real)
- Barra de status (provedor, modelo, sessão)
- Temas claro/escuro (F1)
- Atalhos: Ctrl+Enter (enviar), Ctrl+S (salvar sessão), Ctrl+N (nova sessão), Ctrl+Q (sair), F1 (tema), F2 (ferramentas)

### 3.8 Segurança

`hatcli/security.py` — `SecurityPolicy` bloqueia comandos perigosos:
- `rm -rf /` e `rm -rf ~`
- Fork bombs (`:(){ :|:& };:`)
- `mkfs`, `dd` em dispositivos
- `chmod 777` recursivo na raiz
- `shutdown`, `reboot`, `halt`, `poweroff`
- `curl ... \| bash` e `wget ... \| bash` (pipe remoto para shell)

### 3.9 Contexto de Arquivos (`@arquivo`)

`hatcli/context.py` — permite incluir arquivos na conversa:
```
@src/main.py Explique o que este código faz
```

### 3.10 Memória de Sessão

`hatcli/session.py` — salva histórico em `.hatcli/sessions/`:
- `/session novo <nome>`
- `/session usar <nome>`
- `/session list`
- `/session salvar`
- `/session deletar <nome>`
- `hatcli chat --sessao <nome>`

### 3.11 Sistema de Plugins

`hatcli/plugins.py` — carrega automaticamente skills e agentes de pastas externas:
- `skills_custom/*.py`
- `agents_custom/*.py`

### 3.12 Comandos CLI

| Comando | Descrição |
|---------|-----------|
| `hatcli` | Abre a TUI (padrão) |
| `hatcli ask <msg>` | Pergunta única |
| `hatcli chat [--sessao X] [--modelo Y]` | Chat interativo |
| `hatcli tui` | Interface visual explícita |
| `hatcli skill list\|run <nome> [args]` | Gerenciar skills |
| `hatcli agent list\|run <nome> <msg>` | Gerenciar agentes |
| `hatcli model list\|create\|use\|delete\|export\|import\|rag-add` | Gerenciar modelos customizados |
| `hatcli session list\|deletar <nome>` | Gerenciar sessões |
| `hatcli config` | Mostra configuração |
| `hatcli config-setup` | Configuração interativa do .env |
| `hatcli doctor` | Verificação de saúde |
| `hatcli init <nome>` | Inicializa novo projeto |
| `hatcli version` | Versão |

---

## 4. Como Usar (Exemplos Práticos)

### Pergunta rápida
```bash
hatcli ask "Explique DNS em uma frase"
```

### Usar modelo PDI ANEEL
```bash
hatcli model use pdi-aneel-energia "Qual a estrutura obrigatória de um PDI?"
```

### Gerar relatório anti-glosa
```bash
hatcli skill run pdi_gerar_relatorio_anti_glosa "Energia Sul||2024||50000||15000||300||180||Inspeção focada"
```

### Criar novo modelo customizado
```bash
hatcli model create meu-especialista "Especialista em X" --base qwen4:35b-a3b
# (modo interativo: system prompt, regras, skills, arquivos de contexto)
```

### Adicionar RAG a um modelo
```bash
hatcli model rag-add pdi-aneel-energia ./documentacao.pdf
hatcli model rag-add pdi-aneel-energia ./docs/
```

### Exportar/importar modelo
```bash
hatcli model export pdi-aneel-energia pdi-aneel-energia.json
hatcli model import pdi-aneel-energia.json
```

---

## 5. Como Estender o Projeto

### Criar uma Skill

```python
# skills_custom/minha_skill.py
from hatcli.skills.registry import skill_registry

def minha_skill(args: str) -> str:
    return f"Resultado: {args}"

skill_registry.register(
    "minha_skill",
    "Minha skill personalizada.",
    minha_skill,
)
```

### Criar um Agente

```python
# agents_custom/meu_agente.py
from hatcli.agents.registry import agent_registry

def meu_agente(mensagem: str) -> str:
    return f"Resposta: {mensagem}"

agent_registry.register(
    "meu_agente",
    "Meu agente personalizado.",
    "Você é um assistente especializado.",
    meu_agente,
)
```

### Criar um Modelo Customizado

Via CLI interativo:
```bash
hatcli model create nome "Descrição" --base qwen4:35b-a3b
```

Ou programaticamente (veja `criar_modelo_pdi_aneel.py` como exemplo completo).

### Adicionar RAG a um modelo existente
```bash
hatcli model rag-add nome-do-modelo ./caminho/do/documento.pdf
hatcli model rag-add nome-do-modelo ./pasta/de/documentos/
```

---

## 6. Estado Atual vs Pendente

### ✅ Feito e funcionando
- TUI profissional como padrão
- 3 provedores de LLM (OpenAI, Anthropic, Ollama/hatkg.com)
- 32 skills registradas
- 6 agentes built-in
- 3 modelos customizados com RAG
- Validação de segurança
- Contexto @arquivo
- Memória de sessão
- Sistema de plugins dinâmicos
- Comandos: init, doctor, config-setup, model, session
- Scripts de instalação Linux/macOS/Windows
- Documentação completa (README, contexto.md, CONTRIBUTING.md, LICENSE)

### ⚠️ Limitações conhecidas
- O modelo `qwen4:35b-a3b` pode demorar (timeout) em hardware limitado — usar `llama3.2:1b` para testes rápidos
- O RAG é leve (sem embeddings), adequado para documentos pequenos a médios
- A TUI usa streaming simulado (não streaming real de tokens do provedor)

### 🔄 Pendente (sugestões para continuidade)
- Streaming real de tokens do provedor Ollama/hatkg
- Interface web (FastAPI + frontend)
- Testes automatizados (pytest)
- Integração com GitHub API
- Suporte a múltiplos provedores simultâneos
- Histórico de uso e métricas de tokens

---

## 7. Configuração do .env (atual)

```ini
DEFAULT_PROVIDER=ollama
DEFAULT_MODEL=llama3.2:1b
OLLAMA_BASE_URL=https://api.hatkg.com
OLLAMA_MODEL=llama3.2:1b
HATCLI_API_KEY=f4b8e3f31e3dbad2a792ac39bb946368f3620cfdbcd4eb4787c624eb123a402c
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

1. **Chave de API**: A chave `f4b8e3f31e3dbad2a792ac39bb946368f3620cfdbcd4eb4787c624eb123a402c` está configurada no `.env` para a api.hatkg.com. Não commitar o `.env` (está no `.gitignore`).

2. **Modelo 35B timeout**: O `qwen4:35b-a3b` pode exceder o timeout de 180s em hardware limitado. Para testes rápidos, use `llama3.2:1b`.

3. **PDF PDI-ANEEL**: O arquivo `PDI-ANEELpdf` (33 páginas) está na raiz do repositório do hatkg. O texto extraído está em `docs_pdi/PDI-ANEEL-extraido.md` (54.645 caracteres, 20 chunks RAG).

4. **TUI como padrão**: Executar `hatcli` sem argumentos abre a interface visual Textual. Para usar comandos CLI, informe o comando explicitamente (ex: `hatcli ask`, `hatcli model list`).

---

## 10. Próximos Passos Sugeridos

Se for continuar o desenvolvimento com outra IA:

1. **Ler este arquivo** (`contexto.md`) para entender o estado completo
2. **Rodar `hatcli doctor`** para verificar se tudo está funcionando
3. **Testar o modelo PDI**: `hatcli model use pdi-aneel-energia "qual a estrutura do PDI?"`
4. **Considerar implementar**: streaming real, interface web, testes automatizados
5. **Manter o `.env` fora do versionamento** (já está no `.gitignore`)

---