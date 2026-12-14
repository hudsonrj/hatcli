"""Superpowers - Framework de desenvolvimento de software para a hatcli.

Inspirado no Superpowers de Jesse Vincent (obra/superpowers).
15 skills organizadas em 4 grupos:

Process: brainstorming, writing-plans, executing-plans, subagent-driven-development, dispatching-parallel-agents
Quality: test-driven-development, systematic-debugging, verification-before-completion
Review and git: requesting-code-review, receiving-code-review, using-git-worktrees, finishing-a-development-branch
Meta: using-superpowers, writing-skills, diagnosing-superpowers
"""

from __future__ import annotations

from .registry import skill_registry
from ..tools import read_file, write_file, run_shell, grep_files


# =============================================================================
# PROCESS GROUP
# =============================================================================

def _brainstorming(args: str) -> str:
    """Sessão de brainstorming estruturado para explorar requisitos antes de codificar."""
    contexto = args.strip() or "projeto"
    return f"""🧠 BRAINSTORMING - {contexto}

Perguntas-chave para explorar antes de construir:
1. Qual problema estamos resolvendo?
2. Quem é o usuário final?
3. Quais são os requisitos funcionais essenciais?
4. Quais são os requisitos não-funcionais (performance, segurança, escalabilidade)?
5. Quais tecnologias são mais adequadas?
6. Quais são os riscos principais?

Próximo passo: use /skill sp_writing_plans para criar um plano de implementação."""


def _writing_plans(args: str) -> str:
    """Cria um plano de implementação detalhado passo a passo."""
    contexto = args.strip() or "projeto"
    return f"""📋 PLANO DE IMPLEMENTAÇÃO - {contexto}

Fase 1 - Análise:
  • Ler código existente e entender a estrutura
  • Identificar pontos de integração

Fase 2 - Design:
  • Definir interfaces e APIs
  • Modelar dados se necessário

Fase 3 - Implementação (TDD):
  • Escrever testes primeiro (falharão)
  • Implementar código para passar nos testes
  • Refatorar

Fase 4 - Verificação:
  • Executar todos os testes
  • Revisão de código
  • Verificar edge cases

Fase 5 - Deploy:
  • Commit das mudanças
  • Documentar alterações"""


def _executing_plans(args: str) -> str:
    """Executa um plano de implementação com revisão entre tarefas."""
    contexto = args.strip() or "plano"
    return f"""▶️ EXECUTANDO PLANO - {contexto}

Execução inline com revisão entre tarefas:
1. Contexto único mantido durante toda a execução
2. Revisão final após cada tarefa concluída
3. Verificação antes de prosseguir para a próxima

Use as skills de Quality para validar cada etapa."""


def _subagent_driven_development(args: str) -> str:
    """Desenvolvimento baseado em subagentes com revisão em duas etapas."""
    contexto = args.strip() or "tarefa"
    return f"""🤖 SUBAGENT-DRIVEN DEVELOPMENT - {contexto}

Workflow em duas etapas:
1. Espec compliance - Verificar se a implementação atende à especificação
2. Code quality - Revisar qualidade do código (boas práticas, testes, documentação)

Cada subagente trabalha em um worktree separado para desenvolvimento paralelo."""


def _dispatching_parallel_agents(args: str) -> str:
    """Despacha múltiplos subagentes em paralelo para tarefas independentes."""
    contexto = args.strip() or "tarefas"
    return f"""⚡ DISPATCHING PARALLEL AGENTS - {contexto}

Execução concorrente de subagentes:
• Cada agente recebe um worktree isolado
• Trabalham em tarefas independentes simultaneamente
• Resultados são mergeados após revisão individual"""


# =============================================================================
# QUALITY GROUP
# =============================================================================

def _test_driven_development(args: str) -> str:
    """Ciclo TDD red-green-refactor completo."""
    contexto = args.strip() or "funcionalidade"
    return f"""🔴 TEST-DRIVEN DEVELOPMENT - {contexto}

Ciclo TDD obrigatório:

RED - Escreva o teste primeiro:
  • Teste deve falhar (código ainda não implementado)
  • Teste deve ser específico e verificável

GREEN - Implemente o mínimo necessário:
  • Código apenas para passar no teste
  • Sem otimizações prematuras

REFACTOR - Refatore com segurança:
  • Melhore a estrutura sem mudar o comportamento
  • Execute testes após cada refatoração
  • Confirme que todos os testes ainda passam"""


def _systematic_debugging(args: str) -> str:
    """Depuração sistemática em 4 fases com salvaguarda de arquitetura."""
    contexto = args.strip() or "bug"
    return f"""🐛 SYSTEMATIC DEBUGGING - {contexto}

Fase 1 - Investigação da causa raiz:
  • Reproduzir o bug de forma consistente
  • Coletar logs e evidências
  • Identificar onde o erro se manifesta

Fase 2 - Análise de padrões:
  • Procurar ocorrências similares no código
  • Verificar mudanças recentes (git log/diff)
  • Analisar fluxo de dados envolvido

Fase 3 - Teste de hipóteses:
  • Formular hipótese sobre a causa
  • Testar a hipótese com mudança mínima
  • Validar se o bug foi corrigido

Fase 4 - Implementação da correção:
  • Aplicar correção definitiva
  • Adicionar teste de regressão
  • Verificar todos os testes existentes

⚠️  Salvaguarda: Após 3 tentativas falhas, questione a arquitetura em vez de tentar uma 4ª correção."""


def _verification_before_completion(self_arg: str = "") -> str:
    """Verificação obrigatória antes de considerar uma tarefa completa."""
    return """✅ VERIFICATION BEFORE COMPLETION

Checklist obrigatório antes de finalizar:

□ Todos os testes passam (incluindo novos testes de regressão)
□ Código revisado e aprovado
□ Documentação atualizada
□ Edge cases considerados e testados
□ Nenhum console.log/depurador deixado no código
□ Commit realizado com mensagem descritiva
□ Build/deploy executado com sucesso (se aplicável)

Não marque a tarefa como concluída sem marcar todos os itens acima."""


# =============================================================================
# REVIEW AND GIT GROUP
# =============================================================================

def _requesting_code_review(args: str) -> str:
    """Checklist pré-revisão de código."""
    contexto = args.strip() or "código"
    return f"""🔍 REQUESTING CODE REVIEW - {contexto}

Checklist antes de solicitar revisão:

□ Código segue as convenções de estilo do projeto
□ Funções/métodos têm nomes descritivos
□ Comentários explicam o "porquê", não o "o quê"
□ Testes unitários cobrem o novo código
□ Testes de integração passaram
□ Nenhum dado sensível hardcoded
□ Tratamento de erros implementado
□ Performance considerada (loop ineficiente, queries N+1, etc.)

Quando pronto, use /skill sp_receiving_code_review para processar o feedback."""


def _receiving_code_review(args: str) -> str:
    """Processa feedback de revisão de código."""
    feedback = args.strip() or "feedback não fornecido"
    return f"""📝 RECEIVING CODE REVIEW

Feedback recebido: {feedback}

Passos para responder ao feedback:
1. Agradeça ao revisor pelo tempo
2. Avalie cada ponto do feedback (concorda/discorda com justificativa)
3. Aplique mudanças solicitadas ou explique por que não aplicará
4. Execute todos os testes após as mudanças
5. Solicite revisão novamente se houver mudanças significativas
6. Agradeça novamente após a aprovação final"""


def _using_git_worktrees(args: str) -> str:
    """Gerencia worktrees do Git para desenvolvimento paralelo."""
    nome = args.strip() or "feature-branch"
    return f"""🌳 USING GIT WORKTREES - {nome}

Comandos para desenvolvimento paralelo com worktrees:

  # Criar worktree para uma feature
  git worktree add ../{nome}-feature -b {nome}-feature

  # Listar worktrees
  git worktree list

  # Remover worktree após merge
  git worktree remove ../{nome}-feature
  git branch -d {nome}-feature

Cada worktree é um diretório isolado permitindo desenvolvimento paralelo."""


def _finishing_a_development_branch(self_arg: str = "") -> str:
    """Workflow para finalizar uma branch de desenvolvimento."""
    return """🏁 FINISHING A DEVELOPMENT BRANCH

Workflow de conclusão:

1. Verificar que todos os testes passam
2. Executar revisão de código (sp_requesting_code_review)
3. Resolver qualquer feedback da revisão
4. Fazer rebase na branch principal
5. Fazer merge (preferencialmente --no-ff para preservar histórico)
6. Deletar a branch de feature
7. Implantar e verificar em produção"""


# =============================================================================
# META GROUP
# =============================================================================

def _using_superpowers(args: str = "") -> str:
    """Introdução ao sistema Superpowers da hatcli."""
    return """🦸 USING SUPERPOWERS

Bem-vindo ao sistema Superpowers da hatcli!

Antes de responder a qualquer solicitação, pergunte-se: 'Existe alguma chance, mesmo que mínima, de uma skill Superpowers se aplicar aqui?'

Se sim, invoque a skill relevante antes de prosseguir. Desculpas comuns que não são aceitas:

❌ 'É apenas uma pergunta simples'
❌ 'Vamos explorar o código primeiro'
❌ 'Não quero sobrecarregar o contexto'

Skills disponíveis:
• Process: brainstorming, writing-plans, executing-plans, subagent-driven-development, dispatching-parallel-agents
• Quality: test-driven-development, systematic-debugging, verification-before-completion
• Review: requesting-code-review, receiving-code-review, using-git-worktrees, finishing-a-development-branch
• Meta: using-superpowers, writing-skills, diagnosing-superpowers"""


def _writing_skills(args: str = "") -> str:
    """Criar novas skills seguindo boas práticas (inclui metodologia de teste)."""
    return """✍️ WRITING SKILLS

Metodologia para criar novas skills:

1. CAPTURE INTENT
   • O que a skill deve fazer?
   • Quando ela deve ser disparada?
   • Qual o formato de saída esperado?

2. INTERVIEW AND RESEARCH
   • Pergunte sobre casos extremos
   • Defina formato de entrada/saída
   • Pesquise práticas similares existentes

3. WRITE THE SKILL
   • Nome descritivo (máx 64 caracteres)
   • Descrição clara (máx 200 caracteres, inclua quando usar)
   • Instruções específicas que o agente pode seguir

4. TEST THE SKILL
   • Crie prompts de teste
   • Rode com e sem a skill para comparar
   • Crie avaliações quantitativas se possível

5. ITERATE
   • Reescreva baseado no feedback
   • Repita até estar satisfeito

Use /skill skill_creator para criar skills programaticamente."""


def _diagnosing_superpowers(args: str = "") -> str:
    """Diagnostica problemas no uso do Superpowers e gera relatório."""
    contexto = args.strip() or "sessão atual"
    return f"""🩺 DIAGNOSING SUPERPOWERS - {contexto}

Relatório de diagnóstico:

Verificações:
• As skills Superpowers estão sendo usadas quando aplicável?
• O ciclo TDD está sendo seguido (testes primeiro)?
• A depuração sistemática está sendo aplicada antes de correções?
• As revisões de código estão sendo solicitadas?
• Os worktrees do Git estão sendo usados para trabalho paralelo?

Ações recomendadas:
1. Revisar a sessão para identificar habilidades não utilizadas
2. Criar um pacote scrubbed para relatório de bug se necessário
3. Ajustar as descrições das skills para melhor trigger automático"""


# Registra todas as 15 skills Superpowers
skill_registry.register("sp_brainstorming", "Sessão de brainstorming estruturado antes de codificar.", _brainstorming, safe=True, prompt=True)
skill_registry.register("sp_writing_plans", "Cria plano de implementação detalhado passo a passo.", _writing_plans, safe=True, prompt=True)
skill_registry.register("sp_executing_plans", "Executa plano com revisão entre tarefas.", _executing_plans, safe=True, prompt=True)
skill_registry.register("sp_subagent_driven_development", "Desenvolvimento baseado em subagentes com revisão em duas etapas.", _subagent_driven_development, safe=True, prompt=True)
skill_registry.register("sp_dispatching_parallel_agents", "Despacha múltiplos subagentes em paralelo.", _dispatching_parallel_agents, safe=True, prompt=True)
skill_registry.register("sp_test_driven_development", "Ciclo TDD red-green-refactor completo.", _test_driven_development, safe=True, prompt=True)
skill_registry.register("sp_systematic_debugging", "Depuração sistemática em 4 fases com salvaguarda de arquitetura.", _systematic_debugging, safe=True, prompt=True)
skill_registry.register("sp_verification_before_completion", "Verificação obrigatória antes de considerar tarefa completa.", _verification_before_completion, safe=True, prompt=True)
skill_registry.register("sp_requesting_code_review", "Checklist pré-revisão de código.", _requesting_code_review, safe=True, prompt=True)
skill_registry.register("sp_receiving_code_review", "Processa feedback de revisão de código.", _receiving_code_review, safe=True, prompt=True)
skill_registry.register("sp_using_git_worktrees", "Gerencia worktrees do Git para desenvolvimento paralelo.", _using_git_worktrees, safe=True, prompt=True)
skill_registry.register("sp_finishing_a_development_branch", "Workflow para finalizar uma branch de desenvolvimento.", _finishing_a_development_branch, safe=True, prompt=True)
skill_registry.register("sp_using_superpowers", "Introdução ao sistema Superpowers da hatcli.", _using_superpowers, safe=True, prompt=True)
skill_registry.register("sp_writing_skills", "Criar novas skills seguindo boas práticas.", _writing_skills, safe=True, prompt=True)
skill_registry.register("sp_diagnosing_superpowers", "Diagnostica problemas no uso do Superpowers.", _diagnosing_superpowers, safe=True, prompt=True)
