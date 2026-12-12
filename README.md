# hatcli

Sua própria ferramenta de programação, inspirada no melhor do OpenCode, Codex CLI e Claude Code, com suporte nativo a **skills** e **agentes**.

## Instalação

```bash
pip install -e .
```

## Configuração

Crie um arquivo `.env` na raiz do projeto:

```ini
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-...
# ou use um modelo local via Ollama
OLLAMA_BASE_URL=http://localhost:11434
```

## Uso rápido

```bash
# Modo interativo (chat)
hatcli chat

# Pergunta rápida
hatcli ask "Crie uma função em Python que calcula fibonacci"

# Listar e executar skills
hatcli skill list
hatcli skill run shell "ls -la"

# Listar e executar agentes
hatcli agent list
hatcli agent run coder "Refatore o arquivo src/utils.py"
```

## Estrutura

- `hatcli/` — código-fonte da ferramenta
- `hatcli/skills/` — skills built-in (ferramentas especializadas)
- `hatcli/agents/` — agentes built-in (assistentes especializados)
- `skills_custom/` — suas skills customizadas (exemplo em `skills_custom/`)

## Sessões de conversa (memória)

A hatcli pode salvar o histórico de uma conversa e retomá-la depois. No modo interativo:

```
/session novo projeto-x    # inicia uma nova sessão
/session usar projeto-x    # carrega uma sessão existente
/session list              # lista sessões salvas
/session salvar            # salva a sessão ativa
/session deletar projeto-x # remove uma sessão
```

O histórico é salvo em `.hatcli/sessions/` (arquivo JSON).

## Skills de Git

Skills prontas para trabalhar com repositórios Git:

| Skill | Descrição |
|-------|-----------|
| `git_status` | Estado atual do repositório |
| `git_log` | Histórico de commits recentes |
| `git_diff` | Diferenças não commitadas |
| `git_branch` | Branches locais |
| `git_commit` | Commit com mensagem informada |

Exemplo:

```bash
hatcli skill run git_status
hatcli skill run git_commit "corrige bug no parser"
```

## Criando suas próprias skills

Uma skill é uma função Python que recebe uma string e retorna uma string.
Exemplo (`skills_custom/minha_skill.py`):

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

Depois importe o módulo no seu ponto de entrada (ou rode `hatcli skill run minha_skill "texto"`).

## Criando seus próprios agentes

Um agente tem um `system_prompt` que define seu comportamento:

```python
from hatcli.agents.registry import agent_registry

def revisor_de_codigo(mensagem: str) -> str:
    return f"[Revisor] Analisando: {mensagem}"

agent_registry.register(
    "revisor",
    "Revisa código e sugere melhorias.",
    "Você é um revisor de código sênior e detalhista.",
    revisor_de_codigo,
)
```

Use com `hatcli agent run revisor "revise este código"`.

## Providedores de modelo suportados

- `openai` — OpenAI e APIs compatíveis (Groq, Together, etc.)
- `anthropic` — Claude (Anthropic)
- `ollama` — Modelos locais via Ollama

Escolha em `DEFAULT_PROVIDER` no arquivo `.env`.

