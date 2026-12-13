--- Página 1 ---
GUIA TÉCNICO • EDIÇÃO 09/12/2026
PDI ANEEL: do portfólio à prestação
Fox Prime / Fluxo Claro • Infográfico técnico baseado exclusivamente em PDI-ANEEL.md
0–7
Fases cobertas
Regulação, operação, dados, segurança, IA e entregáveis
Uma leitura completa do módulo
Como cadastrar a obrigação, acompanhar projetos, calcular os indicadores,
controlar a execução e preparar os arquivos destinados à ANEEL.
Obrigação
ROL e saldos
Portfólio
Projetos e KRs
Evidências
Produção e contas
Para quem: equipe técnica, gestores de portfólio, financeiro, auditoria e
responsáveis pela implantação.
Implementação relatada. Sem deploy.
O anexo declara as fases 1-4 completas no branch pdi-aneel-fase1 e,
depois, as fases 5, 6 e 7 feitas. A fase 0 registra a conferência normativa.
Isso não comprova disponibilidade em produção.
O que este artefato comprova
A fidelidade ao conteúdo do anexo. Não houve inspeção do repositório, execução
do sistema, acesso aos modelos da equipe ou revalidação externa das normas e
dos links.
Os passos de operação usam apenas telas, rotas e processos descritos. Onde o
documento traz somente um desenho, o guia o identifica como tal.
Atenção aos números
Fórmulas históricas, aproximações dos KRs e exemplos inconsistentes
recebem ressalvas nas páginas de cálculo e validação.
Fonte-base: cabeçalho; §§2.5, 6-9. Data do retrato documental: 09/12/2026.
01 / 33

--- Página 2 ---
MAPA DE LEITURA
Como interpretar o estado de cada entrega
A posição mais recente do relato prevalece sobre os trechos anteriores de proposta.
Sinal
Como ler
Relatado como feito
O §9 informa implementação no branch. Não equivale
a teste aprovado ou deploy.
Desenho documentado
Modelo, tela, integração ou rota descritos nos §§3-8;
sem conferência de correspondência com o código.
Premissa /
aproximação
Escolha de cálculo ou governança que exige validação
da gestão ou da fonte oficial.
Exemplo didático
Números ilustrativos, sem representar cliente, saldo ou
desempenho reais.
A abertura do anexo diz “estudo, nada foi alterado no repositório”; o §9 adiciona um relato de
implementação no mesmo dia. O PDF preserva essa distinção temporal.
Páginas
Conteúdo
03-07
Negócio, fases, regulação, obrigação e temas
08-11
KRs, AMPERE, Pr, VR, risco, alertas e simulador
12-18
Operação das fases 1-5, com passo a passo
19-21
Obrigação mensal e arquivos da fase 7
22-26
Arquitetura, dados, rotas e segurança
27-29
Exemplo calculado, validações e pendências
30-33
Referências, glossário, rastreabilidade e dicionário público
Sem telas inventadas
As páginas são diagramas explicativos. Não são capturas nem protótipos
de interfaces adicionais.
Fonte-base: §§1, 4-9. Organização editorial deste PDF.
02 / 33

--- Página 3 ---
CONTEXTO DE NEGÓCIO
Quatro papéis; dois circuitos de dinheiro
O portfólio pertence à empresa de energia. O tenant do sistema continua sendo a Fox.
Papel da Fox
Objeto e fonte de pagamento
Gestora
Portfólio da transmissora; serviço pago pela ação GPPDI.
Exemplos: PCT 014-2026, 037-2026, 051-053-2026,
079/080-2026 e 098-2026.
Planejamento
PEQuI
Apoio estratégico de HRZ em 2024, 2025 e 2026; pago pela
GPPDI.
Executora
Projeto específico; pago por seu orçamento. Exemplos:
Zopone FP 0038/2025, FP 068-2026, cabeça de série e
Verene PCT 013-2025.
Auditora
Auditoria técnica e financeira; paga pelo projeto auditado.
Exemplo: Acre, PCT 120-2025.
O texto anuncia “três papéis”, mas sua própria tabela lista quatro. Este guia apresenta os
quatro explicitamente.
As quatro perguntas do gestor
• Quanto investir no ano? Quanto já foi comprometido e gasto?
• O portfólio alcança as metas do PEQuI? Quanto há em risco de glosa?
• Que relatórios, auditorias e entregas vencem? Há projeto “EM ATRASO” na
ANEEL?
• Que resultados foram produzidos: TRL, PI, publicações, titulações e uso?
Separação financeira obrigatória
Despesa de PDI é dinheiro da cliente, em pdi_expenses. Honorários da
Fox seguem em Receivable / Installment. As despesas do projeto não
alimentam entries, DRE, finance.py ou os indicadores financeiros da Fox.
Clientes citadas: TAESA, HRZ, Zopone/Lagos/Acre, Verene e State Grid; associações
ABRATE e IABRATE exigem decisão sobre o enquadramento do portfólio.
Fonte-base: §§1, 3 (regras 1 e 7), 4.4 e 10.
03 / 33

--- Página 4 ---
FASES 0-7
O que o anexo relata como entregue
Os prazos abaixo eram estimativas do plano; não são duração comprovada da implementação.
Fase
Entrega e situação documental
0 • Confirmar
Plano: 1 semana
Conferência de DOU/PROPDI/PEQuI relatada em
09/12. Corrigidos teto de atingimento, KR17 e rubricas.
Há questões ainda abertas.
1 • Portfólio e KRs
Plano: 3-4 semanas
Ciclos, obrigação, projetos, participantes, TRL, CSV,
KRs, AMPERE, Pr, simulador e alertas. Completa no
branch, segundo §9.
2 • Produção e prazos
Plano: 2 semanas
Produção, prazos que viram tarefas e relatório PDF
com retrato guardado. Completa, segundo §9.
3 • Execução
Plano: 3 semanas
Orçamento, despesas e comprovantes, dossiê XLSX,
equipe e horas. NFS-e e NF-e XML incluídas no relato.
Fase
Entrega e situação documental
4 • IA
Plano: 2 semanas
Gráficos e contexto do chat; PDF, tema e triagem.
Ação registrar_producao sem retorno financeiro.
Completa, segundo §9.
5 • Portal
Feito em seguida
Link de leitura por portfólio, sem conta da cliente;
token, expiração, revogação e lista fechada de
campos.
6 • Mensal
Feito
Planilha “0.” da contratante; recolhimentos
FNDCT/MME/CDE, mínimo N/NE/CO e carteira do
grupo.
7 • ANEEL
Feito
Modelos oficiais de Movimentação Financeira e
Relatório Trimestral; XML de início, projeto e
programa; teto semanal por folha.
Falta a passagem controlada para produção
O relato não contém evidência de deploy nem resultados dos testes de
fechamento. Veja as validações das páginas 28-29.
Fonte-base: §9, quadro de fases e atualizações posteriores.
04 / 33

--- Página 5 ---
FASE 0 • BASE REGULATÓRIA
Parâmetros com fonte, ciclo e versão
Valores e regras são reproduzidos do anexo; este PDF não faz uma atualização normativa independente.
Camadas da referência
Lei 9.991
Obrigação e divisão
PROPDI
Instrumentos e contas
PEQuI
Metas e AMPERE
Referência
Papel no módulo
Lei 9.991/2000
Art. 3º: transmissão; art. 4º: divisão; art. 5º: destinação
regional; art. 5º-B: CDE.
REN 1.045/2022
REN 1.074/2023
PROPDI: M1 introdução; M2 diretrizes; M3
instrumentos; M4 execução, monitoramento e
avaliação; M5 contas; M6 comunicação/PI; M7
transição.
PEQuI 2024-2028
Ciclo de 01/01/2024 a 31/12/2028. Dez KRs entre os
vinte compõem o AMPERE, apurado ao fim do ciclo.
Conferência relatada pelo documento
• DOU de 26/09/2023, seção 1, nº 184, páginas 59-68: anexos do PROPDI e
PEQuI. O site cedoc da ANEEL havia retornado 403.
• REN 1.118/2025: o anexo relata correção material da Figura 2 do Anexo VIII,
sem mudança de metas, pesos ou faixas.
• Atingimento limitado a 150%; titulações lato e stricto sensu no KR17;
comunicação e marketing como rubrica.
• Selic sobre saldo não aplicado, conforme PPA; ajuste ainda informado
manualmente.
Regulação é dado
Metas, pesos, faixas de Pr, teto GPPDI, fontes e temas ficam no ciclo.
verified=false exige a indicação “meta a confirmar”; o §2.5 relata os pesos
conferidos como verified=true.
A janela de transferência de recursos não comprometidos para CDE descrita no art. 5º-B
encerrou em 31/12/2025. O anexo destaca a regra restante para projeto reprovado ou sem
execução comprovada.
Fonte-base: §§2.1-2.3, 2.5 e 4.3. Links normativos nas páginas 30-31.
05 / 33

--- Página 6 ---
FASES 1 E 6 • OBRIGAÇÃO
Da ROL à parcela gerida no portfólio
A ROL vem da contabilidade da cliente, acompanhada do documento que sustenta o valor.
Fórmula da obrigação anual do portfólio
required_amount = rol × rate × pdi_share
Transmissão no exemplo do anexo: rate = 0,0100; pdi_share = 0,40.
Destino da obrigação de P&D
Parcela descrita
FNDCT
40%
Projetos regulados pela ANEEL
40%: parcela do
portfólio
MME
20%
Exemplo didático: ROL de R$ 100 milhões × 1% = R$ 1 milhão de obrigação de
P&D. Sua divisão é R$ 400 mil ao FNDCT, R$ 400 mil ao portfólio e R$ 200 mil
ao MME.
O saldo anterior (carried_balance) e a correção (balance_adjustment) são campos próprios. A
fórmula de required_amount não incorpora automaticamente esses saldos.
Operação anual em cinco passos
1. Selecione a cliente e o ciclo; informe segmento e região da sede.
2. Registre ano, ROL, alíquota e parcela de PDI.
3. Anexe a demonstração ou planilha da cliente.
4. Informe saldo anterior e correção apurados pela cliente.
5. Confirme a obrigação: o valor calculado e os dados da confirmação ficam
registrados.
GPPDI: teto de 7%
O documento afirma teto anual sobre o “investimento anual obrigatório”. A
GPPDI integra o custo do portfólio e é auditada. Confirme a base
operacional exata desse teto antes de derivar um valor em reais; o
anexo não explicita a correspondência do denominador com os campos de
obrigação.
O anexo também cita geração a 1%, com isenções e alteração de 2025, e distribuição a
0,50% P&D + 0,50% eficiência. Esses casos exigem validação específica; o foco relatado são
transmissoras.
Fonte-base: §§2.1-2.2, 4.1, 5 e 9 (fase 6). Exemplo de ROL criado apenas para explicar a fórmula.
06 / 33

--- Página 7 ---
FASE 1 • TEMAS E ELEGIBILIDADE
Sete temas; triagem antes da aprovação
A lista de temas é fechada. A classificação humana confirmada não retorna ao modelo.
Tema PEQuI
Código IEA no anexo
TE1 Modernização e Modicidade Tarifária
712
TE2 Eletrificação da Economia e Eficiência Energética
Grupo 1*
TE3 Digitalização, Padrões, Interoperabilidade e
Cibersegurança
622
TE4 Novas Tecnologias de Suporte: IA, RV/RA e
Blockchain
612, 6213, 6214, 711
TE5 Eletricidade de baixo carbono
23; Grupos 3 e 4*
TE6 Armazenamento de Energia
63
TE7 Hidrogênio
Grupo 5*
* Há exceções no arquivo Lista_Temas_IEA.xlsx, citado, mas não anexado à conversa. Não
completar essas exceções por suposição.
Checklist “isto é PDI?”
O anexo lista como exclusões: engenharia de rotina; capacitação; estudo de
viabilidade; compra de dados ou equipamento; software que apenas integra
sistemas; obrigação já remunerada pela RAP.
A IA pode apontar suspeitas a partir da proposta. A decisão de elegibilidade
continua humana, com base na norma e no caso concreto.
Classificação por confiança
A IA sugere TE1-TE7 e subtema IEA; pode responder que não sabe.
Abaixo de 0,70 de confiança, o projeto fica sem tema. O cadastro prevê
também fora_dos_temas.
Transição de regimes
PROPDI: TRL de 1 a 9, com início, alvo e atual.
PROP&D: fase PB, PA, DE, CS, LP ou IM.
O Módulo 7 exige convivência dos dois modelos. Não transformar fase antiga em
TRL sem juízo técnico.
Fonte-base: §§2.2-2.3, 3 (regras 5-6), 4.2 e 8.
07 / 33

--- Página 8 ---
INDICADORES • CATÁLOGO 1/2
KRs de produção, retorno e estratégia
“Valor” é a medida observada. “Atingimento” divide esse valor pela meta e aplica o teto do ciclo.
KR / peso
Valor e meta do ciclo
KR2 • 5%
Valor: quantidade de peças audiovisuais publicadas.
Meta: 20 no ciclo, referência de 1 por trimestre.
Registro: peca_audiovisual com data, URL/evidência.
KR4 • 15%
Valor: retorno financeiro ÷ total investido.
Meta: 1%. Retorno contabilizado no balanço: royalties,
licenciamento, alienação, aluguel e reversão à modicidade.
KR5 • 10%
Regra descrita: tecnologias, produtos, serviços e processos
em uso ÷ total desenvolvido.
Meta: 50%.
Sistema: aproxima por projetos concluídos com resultado em
uso ÷ projetos concluídos.
KR5 requer validação
Um projeto pode gerar mais de um resultado. A aproximação por projeto
não é automaticamente equivalente à métrica por resultado.
KR / peso
Valor e meta do ciclo
KR9 • 25%
Valor: recurso em temas estratégicos ÷ total.
Meta: 50%. TE1-TE7 e IEA sustentam o enquadramento.
KR15 • 15%
Valor: recurso em projetos com TRL > 6 ÷ total.
Meta: 30%.
Escolha do sistema: usa TRL alvo. O documento não resolve
se a norma exige inicial, alvo ou alcançado.
Base de
investimento
O sistema usa custo auditado quando existe e custo previsto
quando não existe. O autor solicita confirmar se “total investido”
deve ser comprometido ou realizado.
Rastreabilidade esperada do cálculo: cada KR retorna numerador,
denominador, valor, meta, atingimento, peso e fonte da meta. O cálculo é feito no
backend com Decimal; o JSON devolve decimais como strings.
Fonte-base: §§2.3, 2.5, 4.4 e 5. Valores reproduzidos do anexo; uso regulatório sujeito às pendências.
08 / 33

--- Página 9 ---
INDICADORES • CATÁLOGO 2/2
KRs de cooperação, pessoas e resultados
O AMPERE usa estes dez KRs. Os pesos somam 100%.
KR / peso
Valor e meta do ciclo
KR16 • 10%
Recursos de terceiros ÷ investimento regulado.
Meta: 10%.
KR17 • 5%
Titulações de pós-graduação ÷ nº de projetos e ações.
Meta: 50%. Inclui lato e stricto sensu; o §2.5 relata a correção
do filtro anterior.
KR18 • 5%
Contagem de patentes e registros de PI.
Meta: 1 por empresa; o quadro da conferência oficial usa “1
pedido”. Confirmar o evento documental elegível.
KR19 • 5%
Publicações Qualis A1-A4 ÷ nº de projetos e ações.
Meta: 50%. Estrato proveniente de lista CAPES importada, sem
IA.
KR20 • 5%
Recurso em instituições de pesquisa de N/NE/CO ÷ total.
Meta: 40% se sede N/NE/CO; 30% se sede S/SE.
Influência no AMPERE
KR9
25%
KR4
15%
KR15
15%
KR5
10%
KR16
10%
KR2
5%
KR17
5%
KR18
5%
KR19
5%
KR20
5%
Cooperativos: dois tratamentos
KRs financeiros são proporcionais ao investimento da cliente. KRs
adimensionais contam de forma igual para as empresas. O custo na ficha
deve representar a parcela da cliente; a produção conta inteira.
O mínimo legal regional citado no art. 5º, II (30%) e a meta regional do KR20 (30% ou 40%)
são controles relacionados, mas não devem ser tratados como uma única regra sem validar
suas bases.
Fonte-base: §§2.1, 2.3, 2.5 e 4.2-4.4.
09 / 33

--- Página 10 ---
CÁLCULO • AMPERE, Pr E VR
Como o desempenho chega ao risco financeiro
Use frações decimais nas contas: 78% = 0,78. O resultado do ciclo não é reconhecimento antecipado.
1 • Atingimento e AMPERE
Para cada KR: rᵢ = min(1,50; max(0; aᵢ ÷ mᵢ))
A = Σ (pesoᵢ × rᵢ)
aᵢ é o valor apurado; mᵢ é a meta. O limite de 150% vem da atualização do
§2.5.
Faixa de AMPERE (A)
Pr descrito no anexo
A < 0,70
Pr = A
0,70 ≤ A < 0,85
Pr = 2 × A − 0,70
A ≥ 0,85
Pr = 1,00
2 • Valor reconhecido:
VR = (RI − Σ glosas) × Pr
RI representa o investimento de referência na equação; as glosas específicas
são deduzidas antes de aplicar Pr.
Tratamento de denominador ou meta zero, dados ausentes e arredondamento não é
especificado no anexo. Não presumir uma regra de fallback.
R$ 1,4 mi
Risco ilustrativo com A = 78%
RI = R$ 10 mi; sem glosas específicas
Pr = 2 × 0,78 − 0,70 = 0,86
VR = R$ 10 mi × 0,86 = R$ 8,6 mi.
Parcela não reconhecida por desempenho = R$ 1,4 mi.
Com glosas específicas: a parcela por desempenho incide sobre RI − Σ glosas.
A perda total em relação a RI é Σ glosas + (RI − Σ glosas) × (1 − Pr). Esta última
expressão é uma derivação algébrica da fórmula de VR.
Evitar duas leituras erradas
O §5 ainda mostra min(valor/meta, 1): é um trecho antigo, superado pelo
teto de 150% no §2.5. A função de “glosa em risco” usa (1 − Pr) ×
investimento: não confundir esse indicador com a soma de todas as
glosas.
Fonte-base: §§2.3, 2.5 e 5. Equações derivadas e exemplo indicados explicitamente como didáticos.
10 / 33

--- Página 11 ---
MONITORAMENTO E SIMULAÇÃO
O painel indica risco; o simulador não grava
KRs e AMPERE são calculados. O relatório emitido congela o retrato utilizado naquela data.
Sinais que exigem ação
Sinal descrito
O que conferir
Prazo em até 30 dias /
vencido
Relatório, auditoria, entrega e prestação de
contas; conferir conclusão e tarefa vinculada.
EM ATRASO na ANEEL
Situação do último CSV. No dicionário, é prazo de
relatório excedido; verificar a data da carga.
KR abaixo da trajetória
§5 descreve proporcionalidade ao tempo; §2.5
detalha o selo anual de 1/5. Validar convivência
dessas regras.
GPPDI acima do teto
Orçado/gasto do ano e base anual aplicável.
Obrigação não coberta
Comparar obrigação e compromissos do ano.
Trimestre sem peça
audiovisual
Planejar/publicar evidência do KR2.
Passo a passo do “e se”
1. Abra a aba Simulador do portfólio.
2. Inclua, retire ou altere projetos no cenário.
3. Compare KRs, AMPERE, Pr e risco.
4. Decida fora da simulação o que efetivamente cadastrar/aprovar. A simulação
não persiste alterações.
Correção do exemplo do anexo
O texto exemplifica A de 0,78 para 0,83 e risco de R$ 1,4 mi para R$ 0,7
mi. Com investimento constante de R$ 10 mi, A = 0,83 dá Pr = 0,96 e risco
de R$ 0,4 mi. Se a base mudar, ela deve ser explicitada.
Trajetória anual relatada: ao menos 1/5 da meta por ano, sem efeito no
reconhecimento. Contagens acumulam n/5; razões permanecem em 1/5,
conforme a descrição do selo no §2.5.
A apuração regulatória do AMPERE ocorre ao fim do quinquênio. O acompanhamento
durante o ciclo é projeção gerencial.
Fonte-base: §§2.3, 2.5, 3 (regra 3), 5 e 7. Correção aritmética editorial.
11 / 33

--- Página 12 ---
OPERAÇÃO • FASE 1
Comece pela cliente, pelo ciclo e pela obrigação
Navegação descrita: Operação → PDI ANEEL → Carteira → Portfólio da cliente.
Preparação e cadastro
1 • Definir o acesso. Operador técnico usa pdi; valores exigem também
pdi_contas. A configuração de parâmetros do ciclo é reservada ao owner no
esboço de rotas.
2 • Conferir o ciclo. Verifique datas, metas, pesos, fontes, teto de atingimento,
faixas de Pr e teto da GPPDI. Marque como conferido apenas o que tem fonte
validada.
3 • Abrir/cadastrar o portfólio. Vincule Client, ciclo, segmento, região da sede,
papéis da Fox e contrato de gestão, quando existir.
4 • Informar a obrigação. Na aba Obrigação e saldo, registre o ano e os dados
contábeis documentados; confirme o cálculo. Veja a página 6.
5 • Iniciar a carteira de projetos. Cadastre instrumentos ou revise a carga
pública antes de confirmar sua incorporação.
A ordem é um roteiro derivado das telas e campos descritos. O anexo não fornece nomes de
botões ou uma sequência real de cliques.
O que cada área mostra no desenho
Área
Uso descrito
Carteira
Cartão por cliente, ordenado por risco: obrigação,
comprometido, realizado, AMPERE projetado, Pr, risco e
alertas; valores recortados por permissão.
Visão geral
Dez KRs com valor, meta e trajetória; AMPERE e Pr.
Projetos e ações
Lista e quadro por situação; filtros de tema, TRL e papel da
Fox.
Demais abas
Obrigação e saldo; Produção; Prazos; Simulador;
Relatórios.
A fonte da ROL é a cliente
O sistema não apura a receita operacional líquida. Não preencher lacunas
com estimativa de IA ou com faturamento da Fox.
Fonte-base: §§3, 4.1, 4.3, 6-7, 9 e 10. Navegação: desenho documentado, sem validação em execução.
12 / 33

--- Página 13 ---
OPERAÇÃO • FASE 1
Cadastre projetos e preserve o histórico de TRL
Um instrumento pode ser projeto, ação ou mecanismo do portfólio.
Ficha do projeto: sequência de conferência
1. Informe tipo, regime, título, resumo e código ANEEL, se existir. O código
preenchido é único por tenant.
2. Selecione tema e IEA; confirme a classificação sugerida.
3. No PROPDI, informe TRL inicial, alvo e atual. No PROP&D, use a fase da
cadeia de inovação.
4. Registre participantes, papéis, CNPJ/identificação, região, instituição de
pesquisa e valores.
5. Informe cadastro, início, duração e fim; preserve custo previsto e auditado
separadamente.
6. Vincule contrato de execução e projeto de tarefas, quando aplicável.
Campos de situação
Valores descritos
ANEEL
carregado; em_execucao; em_atraso; concluido;
cancelado
Interna
ideia; triagem; proposta; aprovado_cliente; cadastrado; …
As reticências são do anexo: os demais estágios internos não estão enumerados.
Mudar TRL exige pessoa e justificativa
Use a operação de TRL da ficha. O histórico registra antes, depois,
justificativa, usuário e instante. A IA pode sugerir; não grava o juízo
técnico. De TRL 6 para 7, o enquadramento no KR15 pode mudar.
Carga pública da ANEEL
1. Cruce os projetos pelo CNPJ da cliente.
2. Revise código, situação, custo previsto, custo auditado e dados cadastrais da
carga.
3. Use a sincronização em simulação por padrão (commit=false); confirme
somente após conferência.
4. Investigue “EM ATRASO” e divergências sem sobrescrever o custo previsto.
O dicionário consultado é de 2022, sem TRL. O anexo não demonstra que o CSV cobre os
projetos PROPDI. Há fallback manual e padrão de cache/prazo inspirado em consultas.py e
cambio.py.
Duração: até 48 meses, prorrogável por 12; ODS/ODI até 60, segundo §2.5. A API limita
planned_months a 60 e a leitura de proposta avisa acima de 48; isso não comprova
autorização da prorrogação.
Fonte-base: §§2.4-2.5, 3 (regras 2 e 5), 4.2, 6-7 e 9.
13 / 33

--- Página 14 ---
OPERAÇÃO • FASE 2
Produção, evidência e prazo viram rotina
As entregas registradas alimentam KRs e a prestação de contas; o retrato preserva o que foi reportado.
Registrar a produção
1. Na Produção do portfólio ou na ficha, escolha o projeto e o tipo de resultado.
2. Informe título, data, URL e arquivo de evidência.
3. Complete o dado específico: Qualis, nível da titulação, valor de retorno ou
marca de uso.
4. Confira e registre a verificação humana; depois revise o KR afetado.
Tipo de output
Alimenta / exige
Peça audiovisual
KR2; publicação e evidência
Retorno financeiro
KR4; valor e respaldo contábil
Resultado em uso
KR5; indicador in_use e evidência
Titulação
KR17; lato ou stricto sensu
Patente / registro de software
KR18; documento do evento elegível
Publicação
KR19; Qualis A1-A4
Prazos e tarefas
1. Registre o prazo regulatório com tipo e vencimento.
2. Acompanhe a tarefa gerada no TaskProject e no calendário de Prazos.
3. Use recorrência trimestral para o planejamento do KR2.
4. Ao cumprir a obrigação, confira a conclusão do prazo e a evidência
correspondente.
Conclusão: janela de 60 dias
O §2.5 descreve relatório final + auditoria contábil e financeira até 60 dias
após fechar a ODS/ODI. O alerta pdi_conclusao vai do fim até cumprir o
relatório final. Verifique também a auditoria; o relato não comprova que o
alerta controle ambas.
Relatório para a cliente
Na aba Relatórios, emita o PDF do portfólio. O sistema descrito guarda JSON +
PDF como retrato, no padrão de revisão de proposta. Consulte os retratos
anteriores para responder o que foi informado em cada data.
TechnicalReport e suas evidências continuam sendo o relatório mensal do pacote de trabalho,
ligado ao projeto PDI; não são automaticamente o relatório regulatório final.
Fonte-base: §§2.5, 3, 4.4, 5-7 e 9.
14 / 33

--- Página 15 ---
OPERAÇÃO • FASE 3
Orçamento e despesa ficam no projeto da cliente
Não lançar a execução de PDI como entrada ou saída do caixa da Fox.
Do planejamento ao dossiê
1 • Orçar. Distribua o previsto por rubrica e ano em pdi_budget_lines.
2 • Registrar. Lance despesa com data, valor, fornecedor, rubrica e
comprovante. XML de NFS-e/NF-e pode ser lido diretamente, sem IA.
3 • Conferir. Revise a linha extraída e o documento. Os estados descritos são
lancada, conferida e glosada.
4 • Acompanhar. Compare orçamento e execução na ficha; preserve os custos
previsto e auditado como campos distintos.
5 • Preparar auditoria. Gere o dossiê XLSX do portfólio e confronte-o com
comprovantes, equipe e horas.
Deduplicação não está detalhada
Document usa bytea e SHA-256, mas o anexo não descreve a regra de
detecção de nota ou despesa duplicada. Não presumir bloqueio
automático.
O prazo de guarda “até 10 anos após aprovação” foi tomado de minuta de 2021 no estudo. A
confirmação no texto final continua pendente.
Rubricas e limites descritos
Rubrica / grupo
Tratamento
RH; serviços de terceiros
Orçamento e execução específicos
Materiais de consumo; permanentes e
equipamentos
Separar itens conforme categoria
Viagens e diárias; startups
Categorias próprias
Comunicação e marketing; auditoria;
outros
Comunicação foi incluída na correção da
fase 0
Taxa de administração
Rubrica própria; até 5% do contratado
segundo a fonte
Mobilização de infraestrutura
Rubrica própria; até 5% do contratado
segundo a fonte
Limite normativo × aviso do sistema
O relato diz que os avisos de 5% comparam orçado/gasto com o custo
previsto. A regra citada usa contratado. Conferir essa base antes de
tratar o aviso como controle conclusivo.
Fonte-base: §§2.2, 2.5, 3, 4.4, 6-7 e 9 (fase 3).
15 / 33

--- Página 16 ---
OPERAÇÃO • FASES 3 E 7
Equipe e horas: mensal e semanal
O relato contém dois limites diferentes. Um não substitui a conferência do outro.
Equipe vinculada ao projeto
1. Relacione os profissionais da equipe ao instrumento.
2. Confira os dados necessários aos arquivos regulatórios; a fase 7 relata CPF
conferido na equipe declarada.
3. Lance/confira horas por pessoa e período.
4. Analise a soma entre projetos e a folha semanal antes de fechar o mês.
176 h/mês
Teto mensal descrito na implementação
Por pessoa, somando todos os projetos
O Módulo 3 citado no anexo exige horas compatíveis com a legislação trabalhista
somando projetos. 176 h/mês é o teto adotado no sistema relatado; não é
apresentado aqui como limite universal extraído da norma.
A rubrica de RH usa homem/hora sem taxas; o texto admite impostos e encargos. Não
adicionar regra de encargos ou vínculo que o documento não especifique.
20 h/semana
Teto tratado na fase 7 pela folha
Base normativa e enquadramento exigem conferência
Caso real descrito pelo autor
A folha GPPDI de novembro de 2026 mostrou duas pessoas com 24 horas na
semana 48, acima da referência de 20 horas mencionada. O documento relata o
achado, sem apresentar neste anexo a regra completa, a decisão de correção ou
o resultado de uma nova conferência.
Operação documentada; tela não descrita
Equipe e horas são entregas relatadas das fases 3 e 7. O anexo não
informa a localização exata dos comandos de importação da folha, dos
avisos semanais ou do cadastro de equipe.
Para fechar o período: confira CPF/equipe, soma mensal entre projetos,
distribuição semanal, custo de RH, evidências e divergências. A verificação
semanal continua necessária mesmo se o total mensal estiver dentro de 176
horas.
Fonte-base: §§2.5, 3 (Professional) e 9 (abertura e atualização da fase 7).
16 / 33

--- Página 17 ---
OPERAÇÃO • FASE 4
IA assistiva, com confirmação humana
Dados públicos e cálculos regulatórios seguem caminhos determinísticos, sem IA.
Uso descrito
Como operar e limitar
Ler proposta/relatório
PDF
O modelo sugere título, duração, participantes e
orçamento por rubrica. A pessoa confere antes de
gravar; §9 relata conferência da soma do orçamento.
Sugerir tema/IEA
Título e resumo → vocabulário fechado. Confiança <
0,70: sem tema. Confirmação humana preservada.
Triar elegibilidade
Checklist de exclusões; o modelo aponta o item
suspeito. A equipe decide.
Registrar produção no
chat
Ação registrar_producao, apresentada em cartão e
confirmada. O §9 exclui retorno financeiro dessa ação.
Ações de dinheiro não entram na IA
O documento veda ações financeiras de PDI pelo modelo. O contexto
também deve obedecer ao recorte pdi / pdi_contas.
Gráficos do catálogo
O modelo escolhe uma chave. O banco preenche os números. O desenho
segue agente.py, com gráfico por chave e ação por cartão.
Chave descrita
Acesso
pdi_investimento_por_tema
Catálogo PDI; conferir
proteção dos valores
pdi_trl_do_portfolio
pdi
pdi_krs_da_cliente
pdi; contexto recortado
pdi_glosa_por_cliente
pdi_contas
Sem IA
CSV da ANEEL; estratos Qualis de lista CAPES importada; KRs, AMPERE e Pr.
A extração direta de XML fiscal também independe de IA.
O investimento por tema é classificado como pdi no catálogo do texto, mas é monetário.
Validar a proteção por pdi_contas, conforme a regra geral de ocultar valores do técnico.
Fonte-base: §§3 (regras 5, 6 e 8), 5, 8 e 9 (fase 4).
17 / 33

--- Página 18 ---
OPERAÇÃO • FASE 5
Portal: um link de leitura por portfólio
Não é conta de cliente nem papel com acesso às demais rotas do sistema.
Criar, compartilhar, acompanhar e revogar
1. No contexto dos relatórios do portfólio, prepare o link de leitura. O anexo
localiza a revogação na aba Relatórios, mas não nomeia o comando de criação.
2. Defina a validade, limitada a 180 dias.
3. Se houver valores em reais, o criador precisa de pdi_contas e deve optar por
mostrá-los.
4. Compartilhe o link com a cliente por canal autorizado da operação.
5. Acompanhe a contagem de acessos e revogue o link quando necessário.
URL
Token no fragmento
API
Token no corpo
Banco
Somente SHA-256
O motivo declarado para não pôr o token no caminho: os caminhos das requisições ficam no
journal. O fragmento da URL é transportado pelo cliente no corpo da chamada à API.
Retorno permitido
Campos excluídos
Indicadores
Notas internas
Projetos a partir de aprovado_cliente
Contrato e papel da Fox
Produção
Despesa e horas
Prazos em aberto
GPPDI
Reais apenas por opção autorizada
Demais dados fora da lista fechada
Controles relatados
Token aleatório de 32 bytes; hash SHA-256 armazenado; uma rota: POST
/v1/portal/pdi. Inexistente, vencido ou revogado retorna o mesmo 404.
Validade máxima de 180 dias; revogação e contagem de acessos.
Login real, vários usuários e histórico por pessoa exigiriam um novo papel e recorte em cada
rota. O documento não relata essa modalidade como implementada.
Fonte-base: §9 (fase 5) e §3 (regra 8). A política de compartilhamento não é detalhada no anexo.
18 / 33

--- Página 19 ---
OPERAÇÃO • FASE 6
Obrigação mensal e carteira consolidada
A planilha “0. HRZ - Obrigações de P&D” é a fonte inicial relatada para nove transmissoras.
Roteiro de conciliação
1 • Separar empresas. Use a aba da concessionária correta e preserve a origem
dos dados.
2 • Conferir obrigação. Revise ROL, P&D a aplicar por ano e recolhimentos
mensais.
3 • Comparar acumulados. Confronte a “0.” com o “1. Controle anual”, além dos
pagamentos e comprovantes.
4 • Checar destinos. Não misture P&D, FNDCT, MME e CDE em uma mesma
coluna de reconciliação.
5 • Conferir região. Verifique a aplicação mínima em N/NE/CO e o KR20.
6 • Consolidar o grupo. Analise a carteira preservando o detalhe de cada
concessionária.
Não há tela mensal especificada
A fase 6 é relatada como feita, mas o anexo não descreve o menu, o
mecanismo de importação, o mapeamento de colunas ou as rotas dessa
operação.
Achados descritos no estudo
Caso
Evidência / consequência
Horizon ES: obrigação
anual
Somas mensais de 2019 e 2020 bateram com o
“Programado”: R$ 15.536,69 e R$ 90.874,01.
FNDCT na coluna MME
Pagamento de R$ 13.474,03 apareceu na coluna
MME (TES); erro detectado pela conferência
acumulada.
LTS: CDE de 2025
Lançada na coluna de P&D; corrigir a classificação
na fonte validada.
NT 694/2026
Segundo o relato, 7 de 9 empresas declararam zero
na aplicação mínima N/NE/CO.
As planilhas, a NT e os comprovantes citados não foram fornecidos nesta conversa. Os
achados são reproduções do autor, sem reexecução da conciliação ou confirmação da
correção final.
Fonte-base: §9 (fase 6). Não reutilizar os valores dos casos como dados de outro portfólio.
19 / 33

--- Página 20 ---
OPERAÇÃO • FASE 7 • PLANILHAS
Preencher o modelo oficial, sem reconstruí-lo
Entregas relatadas: “4. RELATORIOTRIMESTRAL” e “5. MOVIMENTACAOFINANCEIRA”.
Fluxo de preparação descrito
Modelo
Arquivo da equipe
Células
Código A → linha
Revisão
Fórmulas e saldos
1. Trabalhe sobre o próprio modelo, que contém proteção, validações e fórmulas.
2. Preencha apenas as células correspondentes, usando o código da coluna A
para localizar a linha.
3. Confira os números contra a obrigação mensal da “0.” e a execução do
portfólio.
4. Revise L1 (N/NE/CO), CDE e saldo C2, com atenção às ligações externas.
5. Abra a cópia em ambiente sem a pasta original e confira se o saldo continua
inteligível.
O passo 5 é uma recomendação editorial de validação decorrente do problema encontrado. O
anexo não relata teste concluído nem mecanismo automático de reparo das ligações
externas.
Erros que a fonte encontrou
No arquivo Horizon ES
Por que exige conferência
L1 e CDE em zero
A “0.” registrava CDE paga todo mês. A planilha de
saída não refletia esses dados.
C2 ligado a pasta externa
A fórmula apontava para uma referência como
[1]P&D - TES; não abria em outro computador.
Modelos protegidos
Recriar a planilha pode perder fórmulas e validações.
O relato diz que a saída preenche o próprio modelo.
Preparação não é protocolo na ANEEL
O anexo relata arquivos produzidos para a prestação. Não há evidência de
envio, recibo, homologação do leiaute ou aceitação pela ANEEL/PINSE.
A forma de envio PINSE permanece aberta no estudo: até os formulários da plataforma, o
PROPDI remete a modelos e instruções disponibilizados pela ANEEL.
Fonte-base: §§2.5 e 9 (fase 7). Não há modelos de planilha anexados para inspeção neste trabalho.
20 / 33

--- Página 21 ---
OPERAÇÃO • FASE 7 • XML
Início, projeto e programa: saídas distintas
O leiaute comentado da TAESA é citado como referência para projeto e programa.
Arquivo
Tratamento relatado
XML de início / DUTONET
A amostra da equipe reunia nove elementos <PED>.
A saída descrita gera um arquivo por empresa.
XML de projeto /
PROJETOPED
Equipe com CPF conferido; formulário com limites
de caracteres; custo por categoria contábil rateado
entre empresas e executoras.
XML de programa
Adicionado depois, também a partir do leiaute
comentado da TAESA. O anexo não fornece a
especificação completa dos campos.
Roteiro de conferência
1. Identifique empresa e objeto do arquivo.
2. Confira código, dados, equipe/CPF e limites de texto.
3. Reconcilie categorias e rateios com o orçamento.
4. Valide o XML no leiaute oficial aplicável.
5. Guarde a versão efetivamente enviada e o recibo, se houver.
Os passos 4-5 são validações recomendadas para fechar a entrega. O anexo não comprova
validação por esquema, protocolo ou aceite.
DestRecursosEmp: divergência relevante
O XML enviado pela equipe repetia no bloco DestRecursosEmp (ST) o
total já destinado à executora. A implementação relatada omite esse
bloco. Se a ANEEL o exigir, o autor o identifica como primeira conferência
a fazer.
O que não está especificado
• Versão de XSD, catálogo completo de tags e regras de obrigatoriedade.
• Localização na interface e nomes dos comandos de exportação.
• Critérios de arredondamento e ajuste dos rateios por categoria.
• Método de transmissão e retorno do sistema destinatário.
Por isso, o guia não oferece um XML preenchido fictício nem um corpo de API de
exportação. O arquivo regulatório precisa ser conferido no modelo efetivamente
exigido.
A presença de um arquivo gerado não comprova conformidade do conteúdo ou sua aceitação
pelo destinatário.
Fonte-base: §§2.5 e 9 (fase 7). Recomendações de validação identificadas separadamente do relato.
21 / 33

--- Página 22 ---
ARQUITETURA E INTEGRAÇÕES
Um módulo novo sobre peças já existentes
O desenho reaproveita cadastro, contratos, documentos, tarefas, alertas e auditoria.
Frontend
pdi.tsx
API e regras
pdi.py
Cálculo puro
pdi_indicadores.py
Peça existente
Ligação com PDI
Client
EEE cliente: transmissora ou associação; tenant
continua Fox.
Proposal → Contract
Contrato de gestão → portfólio; execução → projeto.
TaskProject / Task
Seções, arquivos, sino, prazo gerado como tarefa e
recorrência trimestral.
TechnicalReport
Relatório mensal e evidências ligados ao projeto
PDI.
Professional
Equipe; rubrica de RH e horas.
Document / leitores.py
Comprovantes em bytea, SHA-256; leitura fiscal
XML direta.
Integração / padrão
Uso descrito
ProposalRevision
Modelo para guardar retratos de relatório JSON
+ PDF.
/v1/alerts
Agrega os alertas calculados do módulo.
agente.py / extracao.py
Catálogo de gráficos, cartões, contexto e leitura
de PDF.
consultas.py / cambio.py
Padrão de cache, prazo e fallback manual para
busca externa.
migrate.py / allow_module /
audit
Migração, autorização modular e auditoria de
escrita.
Receivable / Installment
Honorários da Fox; fluxo existente sem
incorporar despesas PDI.
Frontend descrito: frontend/src/pdi.tsx fora de main.tsx. Modal fora de
.module-page; painel flutuante em div; abas em div com role="navigation";
min-width:0 para quadro largo.
Integrações externas: ANEEL CSV/JSON/XML; CAPES/Qualis importado; planilhas da
contratante; modelos oficiais; XML de início/projeto/programa. O anexo não especifica jobs
automáticos ou conectores de envio.
Fonte-base: §§2.4, 3, 5, 7-9. Caminhos são referências técnicas do documento, sem inspeção de código.
22 / 33

--- Página 23 ---
DADOS • NÚCLEO E REGULAÇÃO
Portfólio, obrigação e parâmetros do ciclo
O texto anuncia dez tabelas, mas nomeia doze. Este guia inventaria as doze, em duas páginas.
Tabela
Campos e relação descritos
pdi_portfolios
client_id; cycle_id; segment T/D/G; hq_region
N/NE/CO/S/SE; management_contract_id; fox_roles
JSON; status; notes; created_at.
pdi_obligations
portfolio_id; year; rol; rate; pdi_share;
required_amount; carried_balance;
balance_adjustment; source_document_id;
confirmed_by; confirmed_at.
pdi_cycles
Nome; starts_on; ends_on; gppdi_cap;
pr_bands_json. Atualização do §2.5 acrescenta
attainment_cap = 1,50.
pdi_kr_params
cycle_id; code; label; weight; target;
target_by_region_json; formula_key; source;
verified.
Convenção declarada: tenant_id em todas as tabelas, id String(36), dinheiro Numeric(14,2). O
PDF não presume constraints, índices ou migrations além dos citados.
Relações centrais
Client
Empresa cliente
Portfolio
Cliente + ciclo
Instruments
Projetos e ações
Cycle
Faixas e tetos
KR params
Metas e pesos
Cálculo
Sem guardar KRs
O que persiste e o que se calcula
A obrigação é calculada e gravada ao confirmar. KRs e AMPERE são
calculados a partir do banco. Ao emitir relatório, um retrato JSON + PDF é
guardado para consulta histórica.
Região importa: hq_region seleciona a meta do KR20. A região e a identificação
da instituição participante sustentam a parcela regional investida.
O controle mensal da fase 6 é relatado, mas seu esquema adicional de armazenamento não
consta no modelo apresentado. Não deduzir tabelas mensais não nomeadas.
Fonte-base: §§2.5, 3 (regras 3-4), 4.1-4.3 e 9 (fase 6).
23 / 33

--- Página 24 ---
DADOS • PROJETOS E EXECUÇÃO
Oito tabelas completam o inventário
O conjunto abaixo se soma às quatro tabelas da página anterior.
Tabela
Principais campos descritos
pdi_instruments
portfolio_id; kind; regime; aneel_code; title/summary;
theme/iea_code; trl_start/target/current;
innovation_phase; product_type; aneel_status;
internal_stage; registered_on; starts_on;
planned_months; ends_on; planned_cost;
audited_cost; third_party_funds; fox_role;
execution_contract_id; task_project_id; strategic_call.
pdi_participants
instrument_id; client_id opcional; name; tax_id; role;
region; is_research_institution; amount.
pdi_trl_history
instrument_id; before; after; justification; user_id; at.
kind: projeto, cooperativo, startup, chamada_estrategica, fip, embrapii, gppdi, programa, outro.
Papel do participante: proponente, cooperada, executora, ICT ou startup. fox_role: gestora,
executora, auditora, nenhum.
Tabela
Principais campos descritos
pdi_outputs
instrument_id; kind; title; date; url; qualis_stratum;
degree_level; amount; in_use; evidence_file_id;
verified_by.
pdi_budget_lines
instrument_id; category; year; planned.
pdi_expenses
instrument_id; category; spent_on; amount; supplier;
document_id; status; note. Sem entry_id.
pdi_deadlines
instrument_id; kind; due_on; done_on; task_id.
Tipos de produto: CD, SW, CM, ME, MS, SM. O anexo não expande essas
siglas.
Fase antiga: PB, PA, DE, CS, LP, IM.
Outputs: peça audiovisual, patente, registro de software, publicação, titulação,
retorno financeiro e resultado em uso.
Não deduzir estrutura adicional
Equipe/horas, portal, conciliação mensal e exportações são relatados, mas
suas tabelas completas não constam no modelo de §4.
Fonte-base: §§4.2-4.4 e 9. Este é o modelo documentado; não é um diagrama extraído do banco em execução.
24 / 33

--- Página 25 ---
API • CONTRATO DOCUMENTADO
Rotas previstas e limites de autorização
O §6 se intitula “esboço”. Não tratar esta lista como documentação de API verificada.
Método / caminho
Uso
GET / POST
/v1/pdi/portfolios
Listar/cadastrar portfólio;
allow_module("pdi").
GET / PATCH
/v1/pdi/portfolios/{id}
Consultar/alterar portfólio.
GET
…/portfolios/{id}/indicators
KRs, AMPERE, Pr;
valores com pdi_contas.
POST
…/portfolios/{id}/simulate
Cenário sem gravar.
PUT
…/portfolios/{id}/obligations/{year}
Obrigação anual;
pdi_contas.
GET / POST
/v1/pdi/instruments
Listar/cadastrar
instrumentos.
GET / PATCH
/v1/pdi/instruments/{id}
Consultar/alterar
instrumento.
Método / caminho
Uso
POST
…/instruments/{id}/trl
Mudança com justificativa.
POST / DELETE
…/instruments/{id}/
participants|outputs|deadlines
Sub-recursos, na notação
do esboço; identificação
de exclusão não
detalhada.
GET / POST
…/instruments/{id}/expenses
Despesas; pdi_contas.
POST
/v1/pdi/aneel-sync?commit=false
CSV; simulação por
padrão.
GET
…/portfolios/{id}/report.pdf
…/portfolios/{id}/dossie.xlsx
Relatório com retrato;
dossiê de auditoria.
GET /v1/pdi/cycles
PUT /v1/pdi/cycles/{id}/params
Ciclos; parâmetros
reservados a owner.
POST /v1/portal/pdi
Rota isolada de leitura;
adicionada no relato da
fase 5.
“…” abrevia /v1/pdi. Recurso de outro tenant: 404. Papel pelo banco; toda escrita passa por
audit(). O relatório em GET cria retrato segundo o desenho: conferir esse efeito na API real.
Fonte-base: §§6 e 9 (fase 5). Corpos JSON, códigos adicionais e rotas das fases 6-7 não foram fornecidos.
25 / 33

--- Página 26 ---
SEGURANÇA E GOVERNANÇA
Permissão vale também para alertas, chat e exportação
A separação pdi / pdi_contas é a regra de acesso a valores descrita no anexo.
Perfil / recurso
Regra documentada
Técnico com pdi
Portfólio, projetos, TRL, produção e prazos. Sem
valores em reais.
pdi + pdi_contas
Obrigação, orçamento, execução e glosa em reais.
Contexto do chat recortado pelos dois módulos.
Owner
Alteração de parâmetros do ciclo no esboço de
rotas.
Cliente pelo portal
Somente lista fechada da rota dedicada; valores por
opção autorizada; sem conta e sem acesso ao
restante da aplicação.
Outro tenant
404; a autorização usa o papel registrado no banco.
Toda escrita
audit(); TRL tem histórico e justificativa específicos.
Associação de técnico, gestor e owner a pessoas reais é decisão de negócio. O anexo não
enumera uma matriz completa de permissões por campo/endpoint.
Controles que precisam atravessar o módulo
• Não vazar valores por cartão, gráfico de investimento, resposta do chat,
contexto da IA, relatório, dossiê ou alerta.
• Manter pdi_expenses fora de entries, /v1/dre, /v1/dashboard e /v1/indicators.
• Revisar lista de campos do portal, inclusive para projetos em estágio anterior à
aprovação.
• Conferir autorização em toda exportação e acesso a documento relacionado.
Conflito de papéis deve aparecer
Se a Fox é executora do projeto e ele entra em contrato de auditoria da
Fox, o sistema avisa. O autor classifica isso como recomendação de
governança, não exigência lida no PROPDI.
A lista acima aplica as regras gerais a superfícies descritas; é roteiro de revisão, sem afirmar
que os testes já foram executados. Tokens do portal não devem aparecer em logs de corpo: o
anexo não informa essa proteção.
Fonte-base: §§3 (regras 1, 5-8), 4.4, 6, 8-10. Revisões recomendadas identificadas no texto.
26 / 33

--- Página 27 ---
EXEMPLO COMPLETO • DIDÁTICO
De dez KRs a R$ 1,4 milhão em risco
Cenário fictício S/SE, investimento do ciclo de R$ 10 milhões e nenhuma glosa específica.
KR
Valor
Meta
rᵢ
Peso × rᵢ
2
20 peças
20
1,00
0,050
4
1%
1%
1,00
0,150
5
25%
50%
0,50
0,050
9
40%
50%
0,80
0,200
15
18%
30%
0,60
0,090
16
5%
10%
0,50
0,050
17
50%
50%
1,00
0,050
18
1 pedido
1
1,00
0,050
19
50%
50%
1,00
0,050
20
24%
30%
0,80
0,040
Exemplos de lastro: KR4 = R$ 100 mil / R$ 10 mi; KR9 = R$ 4 mi / R$ 10 mi; KR15 = R$ 1,8
mi / R$ 10 mi; KR16 = R$ 500 mil / R$ 10 mi; KR20 = R$ 2,4 mi / R$ 10 mi. KR5 pode ser 2 de
8 projetos concluídos na aproximação do sistema.
78%
AMPERE = soma das contribuições
0,050 + 0,150 + 0,050 + 0,200 + 0,090 + 0,050 + 0,050 + 0,050 + 0,050 + 0,040
Reconhecimento: Pr = 2 × 0,78 − 0,70 = 0,86.
VR: R$ 10 mi × 0,86 = R$ 8,6 mi.
Risco por desempenho: R$ 1,4 mi.
Um “e se” de composição
Mantendo a base de R$ 10 mi, se KR9 passa de 40% para 50%, seu atingimento
vai de 0,80 para 1,00. O AMPERE ganha 0,25 × 0,20 = 0,05 e chega a 83%. Pr =
96%; risco = R$ 400 mil.
Adicionar projeto muda os denominadores
O cenário acima troca a composição sem elevar a base. Se entrar um
projeto novo de R$ 2 mi, recalcule todas as razões afetadas e o
investimento em risco. Não some apenas o ganho de um KR.
O KR20 abaixo da meta exige atenção, mesmo se o AMPERE agregado melhorar. Metas
individuais e mínimo legal exigem controle próprio.
Exemplo editorial calculado a partir de §§2.3, 2.5 e 5. Não representa carteira real ou aceite regulatório.
27 / 33

--- Página 28 ---
VALIDAÇÃO • ANTES DO DEPLOY
Fechar a fase exige evidências de teste
O anexo lista verificações exigidas; não apresenta sua execução, seus resultados ou um aceite.
Verificação exigida no anexo
Resultado a demonstrar
Isolamento entre tenants
Recurso de outra organização não é exposto;
404 conforme contrato descrito.
Recorte por módulo
Técnico não recebe valores; chat e indicadores
obedecem pdi / pdi_contas.
Despesa fora da DRE
Nenhuma pdi_expense em DRE, dashboard,
indicadores ou caixa da Fox.
Pr nas três faixas
Casos abaixo de 70%, entre 70-85% e a partir de
85%; testar os limites.
Simulador sem gravação
O cenário não altera registros persistidos.
Fechamento técnico
migrate.py antes do deploy; npm run typecheck;
mapa do CLAUDE.md atualizado.
Complementos de revisão recomendados
Cálculo: atingir 150%; denominador zero; dado ausente; custo previsto/auditado;
arredondamento; glosas específicas; comparação com o exemplo da página 27.
Segurança: portal vencido/revogado; expiração; lista de campos; valores
opcionais; logs de token; exportações e gráfico de investimento.
Operação: CPF, horas entre projetos e semanas; comprovantes fiscais; prazos
final/auditoria; conflito de execução e auditoria.
Arquivos: preservar modelos, fórmulas e validações; eliminar dependência da
pasta do autor; validar XML, rateios e bloco DestRecursosEmp; conferir
aceitação no destinatário.
Estado deste trabalho
Este PDF passou por revisão de conteúdo e de renderização. Isso não
equivale a testes do módulo ou validação de conformidade dos arquivos
regulatórios.
Fonte-base: §9 (critérios de fechamento). Demais verificações são recomendações editoriais derivadas das lacunas documentais.
28 / 33

--- Página 29 ---
PENDÊNCIAS • REGULAÇÃO E NEGÓCIO
O que precisa ser decidido ou confirmado
Pendência não deve ser ocultada por um selo de fase concluída.
Tema
Pergunta que permanece
KR15 / TRL
Conta TRL inicial, alvo ou alcançado? O sistema usa
o alvo.
Base de investimento
Comprometido ou realizado? Usa auditado quando
existe, previsto quando não.
KR5 / KR18
Aceitar proxy por projeto? Qual evento de PI atende
ao “pedido” da meta?
Saldo / Selic / PPA
Como apurar a correção? É informada
manualmente; PPA não está no DOU consultado.
GPPDI / taxas de 5%
Conferir denominadores exatos: obrigatório, previsto
e contratado não são nomes intercambiáveis.
Guarda documental
Confirmar no texto final o prazo de até 10 anos
citado de minuta de 2021.
Tema
Pergunta que permanece
ANEEL / PINSE / XML
Qual formulário e leiaute vigente? DestRecursosEmp
é obrigatório? Houve validação e aceite?
Dados abertos
O CSV inclui PROPDI e TRL? Como representar
projeto não encontrado? Conferir o arquivo efetivo.
Horas
Base e alcance dos limites mensal de 176 e semanal
de 20; regra e tratamento de exceções.
Associações
ABRATE/IABRATE: portfólio próprio ou cooperativo
de EEEs?
Operação da Fox
Quem opera, com que acesso e papel por cliente?
Qual planilha é a fonte e quem a mantém?
Acesso da cliente
Link já relatado. Login real só com novo desenho e
decisão de negócio.
Lacunas de documentação: rotas/telas e esquema das fases 6-7; estruturas de equipe, horas
e portal; regras de dado ausente e arredondamento; evidências de deploy/testes. Não
preencher com funcionalidades presumidas.
Fonte-base: §§2.2, 2.4-2.5, 4-6, 9-10. Divergências de denominador e contagem destacadas editorialmente.
29 / 33

--- Página 30 ---
REFERÊNCIAS • FONTES PRIMÁRIAS
Normas e fontes oficiais citadas pelo autor
Links reproduzidos do anexo; não houve nova leitura normativa nem teste de disponibilidade nesta edição.
01. Lei 9.991/2000 • texto consolidado
Planalto. Base de obrigação, divisão do recurso, destinação regional e CDE. O estudo cita
alterações de 2021 e 2025.
02. REN ANEEL 1.045/2022
Base do PROPDI; o anexo registra bloqueio de leitura automatizada no cedoc.
03. REN ANEEL 1.074/2023
Revisão do PROPDI e anexos. A conferência relatada foi realizada pelo DOU de 26/09/2023.
04. REN ANEEL 1.118/2025
O estudo relata correção da Figura 2 do Anexo VIII, segundo pauta da Diretoria de
15/04/2025.
05. DOU de 26/09/2023 • seção 1, nº 184
Cópia hospedada pela ABRAPCH. Páginas 59-68: REN 1.074 e anexos; PROPDI M1-M7 e
PEQuI. Códigos de autenticidade citados: 05152023092600059 a 05152023092600068, para
conferir em in.gov.br. O documento é oficial; este endereço é um espelho.
06. ANEEL • Temas estratégicos do PEQuI
TE1-TE7 e associação a códigos IEA. As exceções dependem de Lista_Temas_IEA.xlsx.
07. ANEEL • PEQuI aprovado
Notícia de aprovação citada pelo estudo; a base para fórmula e pesos é o anexo normativo,
não a notícia.
Localizadores normativos do estudo: Tabela 4 (pesos); Quadros 1-7 (metas); Tabela 5 (Pr);
Equação 1 do Anexo VIII (VR); M3 itens 14, 27 e 32; M4 itens 14, 18 e 44; Anexo VIII itens 50,
55 e 57.
Fonte-base: §2.5 e lista “Fontes”. Referências organizadas para rastreabilidade, sem certificação de vigência.
30 / 33

--- Página 31 ---
REFERÊNCIAS • DADOS E APOIO
Fontes secundárias e materiais não fornecidos
Fontes comerciais ajudam a interpretar, mas não substituem os anexos oficiais.
08. Dados Abertos ANEEL • Projetos de P&D
CSV, XML e JSON. Estudo relata atualização mensal e carga em 01/12/2026. Dicionário
consultado de 2022; abrangência de PROPDI/TRL pendente.
09. Berkan • Guia PDI
Apoio comercial: KRs, pesos, faixas, exclusões e TRL; usado na pesquisa anterior à
conferência no DOU.
10. ABGi • PEQuI da ANEEL
Fonte secundária comercial.
11. Atlântico • PEQuI e KRs
Fonte secundária comercial.
12. E3P • Risco de glosas
Fonte secundária comercial.
13. mvp³ • PROPDI e startups
O estudo atribui a uma análise de mercado a contrapartida mínima de 10% da startup. Não
tratar como validação normativa concluída.
14. AEVO • Estrutura do PROPDI
Fonte secundária comercial.
Citados, mas não anexados
Planilhas HRZ “0.” e “1.”; modelos “4.” e “5.”; folha GPPDI nov/2026; NT
694/2026; XMLs de início/projeto/programa; leiaute TAESA; PPA;
Lista_Temas_IEA.xlsx; lista CAPES/Qualis; Guia TRL;
repositório/CLAUDE.md.
A comparação de concorrência (SmartPDI/Berkan) no §9 é contexto comercial do autor. Não
comprova função, desempenho ou diferença de produto e não fundamenta requisitos
regulatórios deste guia.
Fonte-base: §§2.2-2.4, 8-9 e lista “Fontes”. Todos os links são os fornecidos no documento-base.
31 / 33

--- Página 32 ---
GLOSSÁRIO E RASTREABILIDADE
O vocabulário e a origem de cada bloco
Uma referência de consulta para a equipe que vai operar e validar o módulo.
Sigla / termo
Significado neste guia
PDI / P&D
Pesquisa, desenvolvimento e inovação / pesquisa e
desenvolvimento.
EEE / ROL / RAP
Empresa de energia elétrica; receita operacional
líquida; receita anual permitida.
PROPDI / PROP&D
Procedimentos do programa atual / regime anterior
de P&D.
PEQuI / GPPDI
Plano Estratégico Quinquenal de Inovação / Gestão
de Portfólio de PDI.
KR / AMPERE
Resultado-chave / Avaliação Multiatributo de
Portfólio de PDI de Empresa de Energia Elétrica.
TRL / PI / ICT
Maturidade tecnológica (níveis 1-9); propriedade
intelectual; instituição científica/tecnológica.
Pr / RI / VR
Proporção de reconhecimento; investimento de
referência na equação; valor reconhecido.
Tenant / retrato
Organização isolada no sistema / registro histórico
congelado JSON + PDF.
Bloco do PDF
Seção do documento-base
Papéis, contexto e dinheiro
§§1 e 3
Regulação, temas e KRs
§§2.1-2.5
Dados e arquitetura
§§3-5
Rotas, telas e IA
§§6-8
Situação e fases 0-7
§9, incluindo atualizações
Decisões e pendências
§§2.2, 2.4-2.5 e 10
Bibliografia
Lista “Fontes”
Limites de fidelidade
Sem funções além do anexo; sem capturas fictícias; sem afirmar deploy,
testes aprovados ou aceite regulatório. Recomendações, derivações
matemáticas e exemplos deste PDF foram identificados como editoriais.
Siglas não expandidas pelo anexo (como ODS/ODI, DUTONET, PINSE e os códigos de
produto) são mantidas como referências de origem. Não deduzir seu leiaute ou significado
operacional completo.
Edição: 09/12/2026 • Português do Brasil • 33 páginas • Documento para consulta e validação
da equipe.
Fonte-base: PDI-ANEEL.md, “Gestão do portfólio de PDI ANEEL - estudo técnico”, Fox Prime / Fluxo Claro, 09/12/2026.
32 / 33

--- Página 33 ---
APÊNDICE • INTEGRAÇÃO DE DADOS
Dicionário público: preserve os nomes de origem
Campos do conjunto Projetos de P&D em Energia Elétrica transcritos no estudo.
Campo de origem
Conteúdo descrito
CodProejeto
Código de 20 caracteres; grafia com
erro no dicionário, conforme o autor.
IdcSituacaoProjeto
CANCELADO; CARREGADO; EM
EXECUÇÃO; EM ATRASO;
CONCLUÍDO.
NomAgente / SigAgente
Nome e sigla do agente.
NumCNPJ
Chave para cruzar com a empresa
cliente.
DscChamPedEstrategico
Chamada estratégica.
DscTituloProjeto
Título do projeto.
QtdMesesDuracaoPrevista
Duração prevista em meses.
SigSegmentoSetorEletrico
Segmento do setor elétrico.
“EM ATRASO” é descrito como prazo de relatório excedido. Não é sinônimo automático de
tarefa interna atrasada ou de desvio físico do cronograma.
Campo de origem
Conteúdo descrito
SigTemaProjeto
Tema registrado no dado público.
SigFaseInovacaoProjeto
PB / PA / DE / CS / LP / IM.
SigTipoProdutoProjeto
CD / SW / CM / ME / MS / SM.
VlrCustoTotalPrevisto
Custo total previsto; preservar
separadamente do auditado.
VlrCustoTotalAuditado
Custo total auditado.
DatCadastroPropostaProjeto
Data do cadastro da proposta.
AnoGarregametno
Ano de carregamento; grafia do
dicionário reproduzida pelo autor.
Contrato de importação ainda precisa de arquivo real
O modelo de dados usa aneel_code e menciona CodProjeto, enquanto o
dicionário é transcrito como CodProejeto. Confirme cabeçalhos, tipos,
atualização, abrangência e mapeamento antes de importar; o CSV não foi
fornecido.
Sem TRL no dicionário de 2022. O anexo não comprova a presença de instrumentos PROPDI
no conjunto; a ausência de um projeto no CSV não demonstra ausência de cadastro na
ANEEL.
Fonte-base: §2.4 e §4.2. Grafias incomuns preservadas para evitar corrigir silenciosamente um contrato de integração.
33 / 33
