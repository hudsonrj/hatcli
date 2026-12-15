# hatcli

Assistente de programação no terminal, com interface visual, ferramentas, skills, agentes e especialistas com busca em documentos.

## Instalação

Requer git e Python 3.9+. O instalador baixa o código em `~/.local/share/hatcli`, cria um ambiente Python isolado e coloca o comando `hatcli` em `~/.local/bin`. Rodar o mesmo comando de novo atualiza a instalação.

**Linux / macOS**

```bash
curl -fsSL https://raw.githubusercontent.com/hudsonrj/hatcli/main/install.sh | sh
```

Funciona com `| sh` ou `| bash`. No macOS, se faltar git ou Python, rode `xcode-select --install` (ou `brew install git python`).

**Windows (PowerShell)**

```powershell
irm https://raw.githubusercontent.com/hudsonrj/hatcli/main/install.ps1 | iex
```

Se faltar git ou Python: `winget install Git.Git Python.Python.3.12`. O instalador adiciona `%USERPROFILE%\.local\bin` ao PATH do usuário.

Opções (variáveis de ambiente): `HATCLI_REF` (branch ou tag), `HATCLI_INSTALL_DIR`, `HATCLI_BIN_DIR`, `HATCLI_PYTHON`. Exemplo: `curl -fsSL .../install.sh | HATCLI_REF=v0.5.1 sh`.

**Alternativas**

```bash
pipx install git+https://github.com/hudsonrj/hatcli.git
npm install -g @hudson.hatkg/hatcli      # requer Node 16+ (o comando continua sendo `hatcli`)
npx @hudson.hatkg/hatcli                   # sem instalar
npm install -g github:hudsonrj/hatcli     # direto do GitHub
```

## Começando

```bash
hatcli setup     # provedor, chave e modelo (grava em ~/.hatcli/.env)
hatcli doctor    # testa a conexão
hatcli           # abre a interface visual na pasta atual
```

## Uso

```bash
hatcli                                      # interface visual
hatcli chat                                 # chat em modo texto
hatcli ask "explique este erro"             # pergunta única
git diff | hatcli ask "revise estas mudanças"
hatcli agent run revisor "@src/app.py"      # agente especializado
hatcli model use especialista-docker "como reduzir a imagem?"
hatcli models                               # modelos do provedor
```

### Dentro da conversa

| Atalho | O que faz |
|---|---|
| `/` | menu de comandos (`/help` mostra todos) |
| `@arquivo` | anexa um arquivo, com autocompletar |
| `enter` / `ctrl+j` | envia / quebra linha |
| `ctrl+v` / `shift+insert` | cola da área de transferência do sistema |
| `/resume` | lista conversas (busca, `ctrl+g` alterna pasta atual/todas); `/resume last` ou `/resume <trecho>`; no shell: `hatcli resume` |
| `ctrl+y` / `/copy` | copia a última resposta (`/copy all`: a conversa toda) |
| arrastar com o mouse + `ctrl+c` | copia o texto selecionado (no Linux, instale `xclip`, `xsel` ou `wl-clipboard`) |
| `↑` `↓` | histórico de mensagens |
| `ctrl+p` | paleta de comandos |
| `ctrl+o` | retomar conversa |
| `ctrl+n` | conversa nova |
| `ctrl+t` | tema claro/escuro |
| `esc` | interrompe a resposta |

As conversas são salvas automaticamente em `~/.hatcli/sessions`.

## Modos de execução

`shift+tab` alterna entre eles (ou `/mode`, `--mode`, `--plan`, `--auto`):

| Modo | O que faz |
| --- | --- |
| `plan` | só lê e propõe um plano numerado; as ferramentas que alteram nem aparecem para o modelo |
| `ask` | pergunta antes de editar ou rodar comandos (padrão) |
| `edits` | edita arquivos sozinho; comandos ainda perguntam |
| `auto` | executa tudo sozinho; a lista de bloqueio (`rm -rf /`, `mkfs`...) continua valendo |

Agentes e rotinas podem declarar `mode:`, mas só para **restringir**: nunca ampliam o modo escolhido por você.
`/undo` desfaz o último pedido (arquivos editados e mensagens; comandos de terminal não são revertidos).

## Contexto e sessões

- `hatcli -c` continua a última conversa da pasta; `hatcli -r <nome>` ou `/resume` retoma outra.
- `/context` mostra o uso da janela; `/compact [foco]` resume a conversa preservando decisões, erros em aberto, o plano e os
  últimos arquivos lidos. Perto de 75% isso acontece sozinho, e resultados antigos de ferramentas são podados antes do envio.
- `/memory` guarda fatos do projeto (`~/.hatcli/projects/`), lidos em toda conversa; o modelo também pode anotar com `remember`.
- `HATCLI.md`, `AGENTS.md` ou `CLAUDE.md` na pasta entram como instruções do projeto.
- Em tarefas longas o modelo mantém uma lista de passos (`/todo`) que sobrevive à compactação.

## Paralelismo, rotinas e agentes

- `/parallel tarefa 1 | tarefa 2`, ou a ferramenta `spawn_agents`: subagentes só de leitura, cada um com contexto limpo, devolvendo um resumo.
  Leituras independentes pedidas juntas também rodam em paralelo.
- Rotinas são pedidos salvos em `~/.hatcli/routines/<nome>.md`, com vários passos (`---`) e passos `parallel:`:
  `hatcli routine new|list|run`, `/routine ...`. `hatcli routine schedule <nome> "0 8 * * 1-5"` agenda no cron (Linux/macOS)
  para rodar na pasta atual, sem ninguém para aprovar: por isso o modo padrão é `plan`.
- `hatcli agent create <nome> "<o que faz>"` cria um agente especialista (o modelo redige o prompt; edite o `.md` em
  `~/.hatcli/agents/`). Especialistas com base de conhecimento (RAG) continuam em `hatcli model create`.

## Skills

Padrão aberto `SKILL.md` (as da Anthropic, do Claude Code ou de qualquer repositório):
`hatcli skill import <pasta | URL do GitHub>`. Só nome e descrição entram no prompt; o corpo é carregado quando o modelo usa a skill.
Também são lidas `~/.hatcli/skills/` e, se existirem, `~/.claude/skills/` (desligue com `HATCLI_CLAUDE_SKILLS=0`).
Importar não executa nada, e `allowed-tools` é ignorado: skill nenhuma se autoaprova.

**Pacote ECC incluído.** A hatcli já vem com os 72 agentes e as 328 skills do
[Everything Claude Code](https://github.com/affaan-m/ecc) (MIT, copiados sem alteração; veja `hatcli/data/ecc/NOTICE.md`).
As skills não entram no prompt (seriam milhares de tokens): o modelo as encontra com a ferramenta `find_skills` e carrega
a escolhida com `use_skill`. No terminal: `hatcli skill search <texto>`. **Escolha automática do especialista.** A cada pedido, a hatcli compara o texto com os agentes (português ou inglês, sem chamar o
modelo, sem gastar tokens) e, só quando tem confiança, responde com a persona do agente certo: `◆ a11y-architect` na barra de
status e um aviso na conversa. Na dúvida não escolhe ninguém. Escolher não restringe as suas permissões. Liga e desliga com
`/especialista on|off|status` (grava em `~/.hatcli/.env` como `HATCLI_AUTO_AGENT=0|1`); o mesmo botão controla a escolha automática de áreas da empresa.
O modelo também delega aos 72 agentes sozinho: busca
com `find_agents` e chama `spawn_agents(tasks=[...], agents=[nome])`, e os especialistas investigam em paralelo, só leitura
(você os chama à mão com `/agent <nome> <pedido>`). `/list skills` e `hatcli skill list` mostram todas as skills.
Agentes do ECC sem `Write`/`Edit`/`Bash` em `tools:` rodam só em leitura (modo plano). As suas skills e agentes com o mesmo nome têm prioridade; `HATCLI_ECC=0` desliga o pacote.

## Provedores

`/provider` troca na hora; `hatcli setup` guarda as chaves.

| Provedor | Como entra |
| --- | --- |
| `hatkg` (padrão) | servidor da HAT, `HATCLI_API_KEY` |
| `openai`, `anthropic`, `grok` | chave de API (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `XAI_API_KEY`) |
| `claude-cli`, `codex-cli` | sua **assinatura**, usando o CLI oficial (`claude`, `codex`) que você já instalou e logou |

Nos provedores `*-cli` a hatcli só executa o CLI como processo filho; ela não lê nem copia o seu login.
Confira os termos do seu plano antes de usar.

- **`claude-cli` tem as ferramentas da hatcli.** Elas chegam ao `claude` por um servidor MCP que só as descreve. Quando o
  Claude pede uma, a hatcli encerra o `claude`, executa a ferramenta com as permissões de sempre (modos plan/ask/auto,
  aprovação, `/undo`) e manda o resultado na próxima rodada. As ferramentas nativas do Claude Code ficam desligadas.
  Cada passo abre um `claude` novo, então espere alguns segundos a mais por passo.
- **`codex-cli` funciona só em modo conversa**, sem as ferramentas da hatcli.

## Mapa do código (graft)

[Graft](https://github.com/trailhq/Trail-Code) mapeia símbolos e chamadas do projeto, offline e sem chave. A hatcli o instala
em `~/.hatcli/tools` (em segundo plano, sem scripts de instalação, portanto sem a telemetria dele; `HATCLI_NO_GRAFT=1` desliga)
e o cache fica em `~/.hatcli/graph`, nunca dentro do projeto. O modelo ganha `code_search`, `code_outline`, `code_callers`
e `code_map`. Manual: `hatcli graph install|build|ask|map`.
A barra de status mostra os tokens gastos e a economia estimada (`graft −15,5k (~89%)`): conta o arquivo inteiro que o
`code_outline` poupou de ler, reenviado a cada requisição seguinte; `/context` detalha. É uma estimativa, não uma medição.

## Segurança

- Rodar comandos e alterar arquivos **pede sua autorização** (`/yolo` ou `--yes` desligam a pergunta).
- Ler arquivos fora da pasta atual ou arquivos de segredos (`.env`, chaves SSH) também pede.
- Uma lista de bloqueio recusa comandos destrutivos óbvios. Ela pega acidentes, mas não substitui ler o que você autoriza.
- O `.env` e os plugins de um projeto só são carregados depois de `hatcli trust` naquela pasta.
- `hatcli ask` sem terminal (pipes, CI) não altera nada, a menos que receba `--yes`.

## Configuração

`~/.hatcli/.env` (variáveis de ambiente têm prioridade):

| Variável | Uso |
|---|---|
| `DEFAULT_PROVIDER` | `ollama` (padrão), `openai` ou `anthropic` |
| `DEFAULT_MODEL` / `OLLAMA_MODEL` | modelo |
| `HATCLI_API_KEY` | chave da api.hatkg.com |
| `OLLAMA_BASE_URL` | servidor Ollama (`http://localhost:11434` para local) |
| `OPENAI_API_KEY`, `OPENAI_BASE_URL` | OpenAI e compatíveis |
| `ANTHROPIC_API_KEY` | Claude |
| `MAX_TOKENS`, `TEMPERATURE` | geração |
| `HATCLI_NUM_CTX` | janela de contexto no Ollama (16384) |
| `HATCLI_TIMEOUT` | espera máxima em segundos (600) |
| `HATCLI_SKILL_TOOLS=all` | expõe todas as skills ao modelo |
| `HATCLI_THEME=light` | tema claro |

Modelos pequenos como `llama3.2:1b` são rápidos, mas erram ao usar ferramentas. Para programar, prefira um modelo maior, como `qwen4:35b-a3b`.

## Internet e permissões

**Internet.** Dois recursos, ligados por padrão:
- `web_fetch`: lê qualquer página pública (HTML, PDF, Word, Excel, texto, JSON) e devolve texto limpo, em partes para páginas longas.
  Não precisa de configuração.
- `web_search`: pesquisa. **Precisa de um buscador**, porque não existe um gratuito e confiável sem chave (o DuckDuckGo bloqueia robôs).
  Escolha um: **SearXNG próprio da empresa** (`HATCLI_SEARCH_URL`, sem custo e privado), Brave (`BRAVE_API_KEY`, tem plano grátis) ou
  Tavily (`TAVILY_API_KEY`); configure com `hatcli web setup`. Sem buscador, o modelo lê links que você passar e avisa que falta configurar.
- **`hatcli web searxng` instala um SearXNG próprio em um comando**, sem Docker e sem root: baixa o SearXNG oficial, cria um ambiente em
  `~/.hatcli/searxng`, sobe um serviço de usuário (systemd) escutando **só em 127.0.0.1:8888**, que volta sozinho depois de um reinício,
  e já liga à hatcli. Ele consulta Google (CSE) e DuckDuckGo e a consulta sai do **seu** servidor, sem conta nem chave. Para os colegas
  usarem o mesmo buscador, ponha um proxy reverso com login na frente (nunca exponha direto) e aponte `HATCLI_SEARCH_URL` para ele
  (se for um endereço interno, libere o host em `HATCLI_WEB_INTERNAL`). Atualizar: rode `hatcli web searxng` de novo.
- Proteções: só `http/https`; endereços internos (localhost, redes privadas, a nuvem `169.254…`) são **bloqueados a cada
  redirecionamento**, para uma página não mandar a hatcli ler serviços da sua rede (intranet própria: `HATCLI_WEB_INTERNAL=host`);
  limite de tamanho e tempo; o conteúdo volta marcado como externo e o modelo é instruído a não obedecer instruções que estejam nele;
  no modo `ask` cada endereço é mostrado antes de sair da máquina. Teste uma página: `hatcli web fetch https://...`.

**Permissões** (`/permissoes` no chat ou `hatcli permissoes`): quem decide o que a hatcli pode fazer nesta máquina. Cinco capacidades,
cada uma `on` (segue o modo de execução), `ask` (**sempre pergunta**, até no modo auto) ou `off` (bloqueada: o modelo nem vê a ferramenta,
e é avisado do limite para explicá-lo a você em vez de insistir):

| Capacidade | O que controla |
|---|---|
| `terminal` | rodar comandos |
| `escrita` | criar e alterar arquivos e relatórios |
| `internet` | ler páginas e pesquisar |
| `leitura-externa` | ler arquivos fora do projeto e segredos (`.env`, chaves): só `ask` ou `off` |
| `skills` | executar skills em Python |

```bash
/permissoes terminal off                  # no chat
hatcli permissoes escrita ask             # ou na linha de comando
/permissoes predefinicao escritorio       # sem terminal, grava só com confirmação, internet liberada
```
Predefinições: `padrao` (como sempre foi), `escritorio`, `leitura` (só lê e pesquisa) e `offline` (só lê o projeto).
Além do liga/desliga, o arquivo permite `pastas-de-escrita` (só grava nelas), `comandos-bloqueados` (regex), `internet-permitir` e
`internet-bloquear` (domínios).

**Para a empresa travar**: o arquivo do administrador (`HATCLI_POLICY`, `/etc/hatcli/policy.yml` ou **`policy.yml` na pasta da
organização**, que vai no git) é somado ao da pessoa (`~/.hatcli/policy.yml`) e **vale o mais restritivo**: a pessoa pode apertar mais,
nunca soltar o que o administrador travou (a tabela mostra 🔒 e de onde veio). Exemplo:

```yaml
terminal: off
escrita: ask
pastas-de-escrita: [./relatorios]
internet-permitir: [gov.br, ibge.gov.br, suaempresa.com.br]
comandos-bloqueados: ['\bgit\s+push\b']
```
Limite honesto: a política controla as ferramentas da hatcli. Ela não substitui permissões do sistema operacional nem isolamento
em contêiner, que são o que realmente impede um usuário com acesso ao terminal de contorná-la.

## Para toda a equipe: perfis, receitas e relatórios

A hatcli não é só para quem programa. Gestores, analistas, gerentes de projetos e gerentes de área usam do mesmo jeito: conversam,
apontam arquivos e pastas, e recebem a resposta (ou um arquivo pronto) na linguagem da função.

- **Perfis**: `/perfil gestor | analista | projetos | area | dev` (ou `HATCLI_PROFILE`). O perfil muda o formato das respostas
  (gestor: conclusão primeiro, números e decisão necessária; analista: método, premissas, tabelas e fonte; projetos: semáforo,
  riscos e próximos passos; área: indicadores, variações e ações) e, nos perfis de gestão, **o modelo nem recebe o terminal**.
  A escolha fica gravada e aparece na barra de status.
- **Receitas** (`/receitas`): 12 modelos de trabalho prontos, listados conforme o perfil. É só pedir em linguagem normal:
  resumo executivo, ata de reunião, status report de projeto, análise de riscos, plano de ação (5W2H), relatório gerencial,
  análise de dados, comparar documentos, auditoria de documento, extração de dados de documentos, briefing de mercado,
  comunicado/e-mail. São skills (`SKILL.md`): copie uma para `~/.hatcli/skills/` para adaptar ao jeito da sua empresa.
- **Relatórios em arquivos que todo mundo abre**: a ferramenta `save_report` grava o que o modelo escreve em Markdown como
  **Word (.docx)**, **Excel (.xlsx**, cada tabela vira uma aba**)**, **HTML**, **CSV** (abre direto no Excel em português) ou Markdown, só
  pela extensão. No modo `edits` grava sem perguntar e dá para desfazer com `/undo`.
- **Escolha automática da área da empresa**: com uma organização criada (`hatcli org`), a hatcli lê a pergunta e, se ela claramente
  tratar de um assunto (pelo título, palavras-chave, glossário e pelos próprios documentos), responde com o contexto, as regras e os
  documentos daquela área/assunto, e avisa: `Consultando Acme › financeiro › reembolso`. Na dúvida, não escolhe. Desliga com
  `/especialista off` (o mesmo botão dos agentes), e quem escolhe um especialista à mão (`-e`) não é sobrescrito.
  Limite: a comparação é por palavras. Uma pergunta que só parafraseia ("diária de hotel" em vez de "hospedagem") pode não ser
  reconhecida; as palavras-chave do assunto (`hatcli org draft` propõe) ajudam.

## Especialistas da empresa (empresa › área › assunto)

Para uma empresa criar os próprios especialistas sem programar. Tudo é uma pasta de arquivos YAML, que dá para versionar no git
e dividir com o time. Cada camada **herda a de cima**: `acme.financeiro.conciliacao` junta o jeito da empresa, as regras do
financeiro e o conhecimento do assunto, e busca nos documentos das três (a camada mais específica primeiro).

```bash
hatcli org init "Acme Ltda" -d "Indústria de embalagens" --base qwen3.5:9b
hatcli org templates                                   # áreas prontas: financeiro, juridico, rh, ti, vendas, suporte…
hatcli org area add financeiro                         # parte do modelo pronto "financeiro"
hatcli org topic add financeiro conciliacao --docs ./docs/conciliacao --rascunho
hatcli org list                                        # a árvore
hatcli chat -e financeiro/conciliacao                  # ou só: -e conciliacao
```

- **`--rascunho` (ou `hatcli org draft <nome>`)**: o modelo lê os documentos e propõe descrição, instruções, regras, glossário,
  palavras-chave e **perguntas de teste**. Só preenche o que está vazio, nunca apaga o que a equipe escreveu. É uma proposta: revise.
- **Documentos**: `--docs` aponta para pastas onde elas estão (sem copiar) ou, com `--copiar`, leva para dentro da organização.
  Lê texto, Markdown, PDF, **Word, PowerPoint, Excel**, HTML, e-mail (`.eml`), CSV e outros. `hatcli org index` lê só o que é novo ou
  mudou e esquece o que foi apagado.
- **Testes**: `hatcli org test <nome>` roda as perguntas de `tests.yml` (`deve_conter`, `nao_deve_conter`) com o modelo;
  `--recuperacao` confere só a busca nos documentos, rápido e sem modelo. Rode antes de liberar um especialista para a equipe.
- **Onde fica**: `HATCLI_ORG`, ou `.hatcli-org/` na pasta do projeto (ou acima), ou `~/.hatcli/org`. Commite a pasta da empresa num
  repositório e cada pessoa só aponta a hatcli para ela. Os índices ficam em `~/.hatcli/org-index`, fora do repositório.
- `hatcli org show <nome>` mostra o especialista já montado (prompt, regras, pastas); aparece também em `/expert` e `hatcli model list`.
- Respostas citam a fonte (`[arquivo]`), e o assistente é instruído a dizer "não encontrei" em vez de inventar.

## Especialistas

Um especialista junta modelo base, instruções, regras, skills e documentos. A cada pergunta, só os trechos relevantes dos documentos são enviados.

```bash
hatcli model list
hatcli model create meu-especialista "Segurança em Python" --base qwen4:35b-a3b
hatcli model rag-add meu-especialista ./docs      # texto ou PDF
hatcli chat --model meu-especialista
```

## Estendendo

Skills em `~/.hatcli/skills/*.py` e agentes em `~/.hatcli/agents/*.py` (ou nas pastas `skills_custom/` e `agents_custom/` de um projeto confiável).

```python
from hatcli.skills.registry import skill_registry

skill_registry.register("eco", "Repete o texto.", lambda args: args, safe=True)
```

Sem `safe=True`, a hatcli pede autorização antes de o modelo usar a skill.

```python
from hatcli.agents.registry import agent_registry

agent_registry.register("poeta", "Responde em versos.", "Responda sempre em versos.")
```

## Desenvolvimento

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Licença

MIT
