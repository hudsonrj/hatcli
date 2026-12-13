# hatcli

Sua própria ferramenta de programação, inspirada no melhor do OpenCode, Codex CLI e Claude Code, com suporte nativo a **skills**, **agentes**, **memória de sessão**, **contexto de arquivos**, **validação de segurança** e uma **interface visual (TUI) profissional**.

---

## 🖥️ Interface Visual (TUI)

A hatcli inclui uma interface visual moderna no estilo OpenCode, executada diretamente no terminal:

```bash
hatcli tui
```

### Recursos da TUI

| Recurso | Descrição |
|---------|-----------|
| 📊 **Sidebar** | Navegação por sessões, skills e agentes |
| 💬 **Chat interativo** | Histórico de conversa com markdown |
| ⚡ **Streaming** | Respostas do LLM aparecem em tempo real |
| 🔧 **Painel de ferramentas** | Acompanhe execuções de shell, skills e chamadas de função |
| 🎨 **Temas** | Claro/escuro (F1 para alternar) |
| ⌨️ **Atalhos** | Ctrl+Enter enviar, Ctrl+S salvar sessão, Ctrl+N nova sessão, Ctrl+Q sair |
| @arquivo | Inclua arquivos na conversa com `@caminho/arquivo` |

### Layout da TUI

```
┌─────────────────────────────────────────────────────────┐
│ hatcli ⏰                                             │
├──────────┬─────────────────────────────────────────────┤
│          │                                             │
│ Sessões  │  Você: Olá, hatcli!                        │
│          │                                             │
│ Skills   │  hatcli: Olá! Como posso ajudar?          │
│          │                                             │
│ Agentes  │  🔧 run_shell... (painel de ferramentas)   │
│          │                                             │
│          │  [Digite aqui...] [Enviar]                │
└──────────┴─────────────────────────────────────────────┘
    Provedor: ollama | Modelo: llama3.2:1b | Sessão: x
```

---

## 🚀 Instalação rápida

```bash
git clone https://github.com/hudsonrj/hatcli.git
cd hatcli
python3 -m venv .venv --without-pip
curl -sS https://bootstrap.pypa.io/get-pip.py -o /tmp/get-pip.py
.venv/bin/python /tmp/get-pip.py
source .venv/bin/activate
pip install -e .
cp .env.example .env
```

### Configuração recomendada (api.hatkg.com)

O provedor padrão está configurado para usar a API da `api.hatkg.com`:

```ini
# .env
DEFAULT_PROVIDER=ollama
DEFAULT_MODEL=llama3.2:1b
OLLAMA_BASE_URL=https://api.hatkg.com
OLLAMA_MODEL=llama3.2:1b
HATCLI_API_KEY=sua-chave-aqui
MAX_TOKENS=4096
TEMPERATURE=0.7
```

Para modelos mais capazes (35B com raciocínio, vision e tools):

```ini
DEFAULT_MODEL=qwen4:35b-a3b
OLLAMA_MODEL=qwen4:35b-a3b
```

Modelos disponíveis na hatkg.com:
- `llama3.2:1b` — rápido, texto e ferramentas
- `qwen4:35b-a3b` — 35B, texto, ferramentas, imagens e raciocínio (thinking)
- `qwen4:35b-a3b-maxctx` — contexto estendido (1M tokens)
- `qwen4:35b-a3b-maxctx-omb-64k` — versão otimizada

Para usar provedores alternativos, defina `DEFAULT_PROVIDER=openai` ou `anthropic` com suas respectivas chaves.

---

## ⚡ Uso rápido

```bash
# Pergunta única (CLI)
hatcli ask "Crie uma função Python que calcula fibonacci"

# Modo interativo (CLI)
hatcli chat
hatcli chat --sessao meu-projeto

# Interface visual (TUI)
hatcli tui

# Listar e executar skills
hatcli skill list
hatcli skill run calcular "2 + 3 * 4"
hatcli skill run git_status

# Listar e executar agentes
hatcli agent list
hatcli agent run coder "Refatore este arquivo"
hatcli agent run revisor "def foo(): pass"
hatcli agent run arquiteto "Projete uma API REST"
hatcli agent run testador "Gere testes para a função soma"

# Verificar saúde da instalação
hatcli doctor

# Inicializar um novo projeto
hatcli init meu-projeto

# Configuração interativa
hatcli config-setup
```

---

## 🧠 Funcionalidades principais

### 1. Múltiplos provedores de LLM
- **OpenAI** e APIs compatíveis (Groq, Together, etc.)
- **Anthropic** (Claude)
- **Ollama** (modelos locais)

Configure em `DEFAULT_PROVIDER` no arquivo `.env`.

### 2. Skills (ferramentas especializadas)

Skills são funções Python expostas ao LLM via function calling.

| Skill | Descrição |
|-------|-----------|
| `ola` | Saudação de exemplo |
| `contar_palavras` | Conta palavras e caracteres |
| `inverter` | Inverte uma string |
| `maiusculo` | Converte para maiúsculas |
| `data_hora` | Data e hora atual |
| `calcular` | Expressão matemática simples |
| `listar_diretorio` | Lista conteúdo de um diretório |
| `git_status` | Estado do repositório Git |
| `git_log` | Histórico de commits |
| `git_diff` | Diferenças não commitadas |
| `git_branch` | Branches locais |
| `git_commit "msg"` | Commit com mensagem |

### 3. Ferramentas nativas (chamadas pelo LLM)
- `run_shell` — executa comando de shell
- `read_file` — lê arquivo
- `write_file` — escreve arquivo
- `list_files` — lista arquivos (glob)
- `grep_files` — busca texto em arquivos

### 4. Agentes (assistentes especializados)

| Agente | Descrição |
|--------|-----------|
| `geral` | Assistente de propósito geral |
| `coder` | Programador sênior |
| `pesquisador` | Pesquisa e resumos |
| `revisor` | Revisa código (bugs, segurança, code smells) |
| `arquiteto` | Arquitetura de software e design de sistemas |
| `testador` | Qualidade de software e criação de testes |

### 5. Memória de sessão

Salve e retome conversas no modo interativo:

```
/session novo projeto-x    # cria uma nova sessão
/session usar projeto-x    # carrega uma sessão existente
/session list              # lista sessões salvas
/session salvar            # salva a sessão ativa
/session deletar projeto-x # remove uma sessão
```

Também: `hatcli chat --sessao projeto-x`

### 6. Contexto de arquivos (@arquivo)

Inclua arquivos na conversa:

```
@src/main.py Explique o que este código faz e sugira melhorias.
```

### 7. Validação de segurança

Comandos perigosos são bloqueados automaticamente:
- `rm -rf /` e `rm -rf ~`
- Fork bombs
- `mkfs`, `dd` em dispositivos
- `chmod 777` recursivo na raiz
- Desligamento/reinício do sistema
- `curl ... \| bash` (pipe remoto para shell)

### 8. Sistema de plugins dinâmicos

Coloque arquivos `.py` nas pastas `skills_custom/` e `agents_custom/` e eles serão carregados automaticamente.

---

## 📁 Estrutura do repositório

```
hatcli/
├── hatcli/                 # código-fonte
│   ├── __init__.py
│   ├── cli.py              # ponto de entrada (Typer)
│   ├── config.py           # leitura de .env
│   ├── provider.py         # interface base de provedores LLM
│   ├── openai_provider.py
│   ├── anthropic_provider.py
│   ├── ollama_provider.py  # modelo local
│   ├── tools.py            # 5 ferramentas nativas
│   ├── chat.py             # motor de conversa (CLI)
│   ├── security.py         # validação de comandos perigosos
│   ├── context.py          # processamento de @arquivo
│   ├── plugins.py          # sistema de plugins dinâmicos
│   ├── session.py          # memória de sessão (JSON)
│   ├── tui/                # interface visual (Textual)
│   │   ├── __init__.py
│   │   └── app.py          # aplicação TUI principal
│   ├── skills/             # sistema de skills
│   │   ├── base.py
│   │   ├── registry.py
│   │   ├── builtin.py      # skills built-in
│   │   └── git_skills.py   # skills de Git
│   └── agents/             # sistema de agentes
│       ├── base.py
│       ├── registry.py
│       └── builtin.py      # agentes built-in
├── skills_custom/          # suas skills customizadas
├── agents_custom/          # seus agentes customizados
├── .env.example
├── .env
├── .gitignore
├── pyproject.toml
├── LICENSE
├── CONTRIBUTING.md
└── README.md
```

---

## 🛠️ Criando suas próprias skills e agentes

Exemplo de skill customizada (`skills_custom/minha_skill.py`):

```python
from hatcli.skills.registry import skill_registry

def minha_skill(args: str) -> str:
    return f"Você digitou: {args}"

skill_registry.register(
    "minha_skill",
    "Minha skill personalizada.",
    minha_skill,
)
```

Exemplo de agente customizado (`agents_custom/meu_agente.py`):

```python
from hatcli.agents.registry import agent_registry

def meu_agente(mensagem: str) -> str:
    return f"Resposta do meu agente: {mensagem}"

agent_registry.register(
    "meu_agente",
    "Meu agente personalizado.",
    "Você é um assistente especializado.",
    meu_agente,
)
```

---

## 📄 Licença

MIT