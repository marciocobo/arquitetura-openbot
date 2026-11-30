# Tasks

## 1. Validação da plataforma OpenBot

- [x] 1.1 Testar na VPS os gatilhos de GitHub lidos no código da v0.79.0 (`issue.opened`, `issue.labeled`, comentário, `pr.merged`) com um repositório descartável; registrar em `docs/plataforma.md` o evento recebido e a execução iniciada de cada um; confirmar também que o payload traz a conta que abriu a issue, adicionou o rótulo ou comentou (D14)
- [ ] 1.2 Testar num repositório descartável dois eventos de GitHub em issues diferentes ao mesmo tempo (devem rodar em paralelo) e dois na mesma issue (o segundo deve esperar); registrar em `docs/plataforma.md` e confirmar a proteção do `Despachante` contra passar do `limite_paralelo` (D3, Risks)
- [x] 1.3 Verificar como um agente consegue criar issues, rótulos e comentários e ler o status do CI com a conexão GitHub do OpenBot (sem `gh` no container); registrar o método que funcionou com um comentário de teste criado e apagado
- [x] 1.4 Confirmar que `claude-opus-5-5` está disponível para agentes no OpenBot e medir o uso de CPU e memória do container durante uma execução de fluxo e o uso dos outros projetos da VPS (`docker stats`, `free -h`); registrar em `docs/plataforma.md`
- [x] 1.5 Atualizar `design.md` (D2, D3 e Risks) com o plano A ou B escolhido a partir dos resultados 1.1, 1.2 e 1.3, e conferir com `openspec validate estruturar-time-agentes-openbot`

## 2. Estrutura do repositório e registro de projetos

- [x] 2.1 Criar as pastas `agentes/`, `fluxos/`, `modelos/repo-projeto/`, `projetos/` e `docs/` com um `README.md` explicando cada uma; verificar com `ls` e leitura do README
- [x] 2.2 Definir o formato de `projetos/registro.yaml` (identificador, repositório, plataformas, stack, ADR, comandos de verificação, `publica_em_producao`, `situacao`: `em-adaptacao` ou `ativo`) com um projeto de exemplo comentado, e um script `scripts/validar-registro.py` que acusa campos obrigatórios ausentes; verificar rodando o script com um item válido e um incompleto
- [x] 2.2.1 Incluir `limite_paralelo: 2` no `registro.yaml` e no `scripts/validar-registro.py` (inteiro de 1 a 6); verificar com um valor válido e um inválido
- [x] 2.2.2 Incluir no `registro.yaml` o dono do time e, por projeto, `responsaveis` e `solicitantes` (contas do GitHub), com validação no `scripts/validar-registro.py` (conta repetida nos dois papéis, projeto sem responsável); verificar com um registro válido e um inválido
- [x] 2.3 Tornar este repositório público (sem dados de infraestrutura no conteúdo nem no histórico; decisão de 28/11), dar à conta `dev-agentes` push sem administração, proteger a `main` dele (PR obrigatório, merge só do dono) e verificar, de dentro do container, que o clone e o push numa branch funcionam e o push na `main` é recusado

- [x] 2.4 Criar neste repositório o modelo de issue `conectar-repo.yml` (endereço, plataformas, stack, publica em produção) e o rótulo `conectar-repo`; verificar o formulário renderizado no GitHub

## 3. Definição dos agentes

- [x] 3.1 Escrever `agentes/_regras-comuns.md` com os limites de Git, GitHub, segredos, VPS e o contrato de saída (spec `time-agentes`), incluindo: usar o MCP do GitHub e só usar `curl` para o que ele não cobre (status do CI, apagar comentário), sem exibir token; nunca alterar configurações, proteções ou rulesets, mesmo com a permissão de administração do app (D14); revisar contra cada requirement da spec
- [x] 3.2 Escrever `agentes/orquestrador.md` (verificação de autor por papel conforme D14, `/assumir`, triagem, formato do plano, quebra em tarefas, rótulos, dependências, resumo na issue) com um exemplo de plano para uma especificação fictícia
- [x] 3.3 Escrever `agentes/arquiteto.md` (ADR, OpenAPI, estrutura KMP de módulos, critérios de revisão `ok`/`ajustar`) e `modelos/adr.md`
- [x] 3.4 Escrever `agentes/ux.md` (fluxo, telas, estados de vazio/erro/carregamento, acessibilidade, textos) com o formato de entrega que Android, iOS e Web consomem e que o `QA` compara item a item com as capturas de tela (layout, textos, cores, tamanhos, quatro estados); verificar com a especificação de uma tela fictícia
- [x] 3.5 Escrever `agentes/android.md`, `agentes/ios.md` e `agentes/web.md` com stack (D7), pasta de trabalho por issue (D5), branch, testes unitários com cobertura ≥ 90% por módulo e uso do CI
- [x] 3.5.1 Escrever `agentes/backend-dados.md` com PostgreSQL (convenções de D7, migrações só aditivas por padrão, seeds fictícios, proibição de acessar bancos de produção) e `modelos/convencoes-postgresql.md`; revisar contra os requirements de banco das specs `registro-projetos` e `validacao-ci`
- [x] 3.6 Escrever `agentes/qa.md` a partir das instruções do `QA` atual, acrescentando o ciclo de validação de D12 (comparação com a spec, testes visuais, regressivo, CI e cobertura ≥ 90%), a nota de 0 a 10 com o formato do relatório, a regra de só apontar problemas com base na spec, no `UX`, na `main` ou no CI, QA pós-merge e regra para projetos que publicam em produção; verificar aplicando as instruções a um relatório fictício com nota 10 e outro com nota 7
- [x] 3.7 Criar os oito agentes no OpenBot com as instruções e os modelos de D8, "Parallel threads" ≥ 2 em cada agente e "Threads at the same time" do servidor em 8 (D4), sem alterar `Dev`, `QA` e `Telegram Orchestrator` atuais; verificar a lista de agentes no app e registrar em `docs/agentes.md`

## 4. Modelo de repositório de projeto

- [x] 4.1 Criar `modelos/repo-projeto/.github/ISSUE_TEMPLATE/` com `spec.yml`, `bug.yml` e `fix.yml` (D9); verificar o formulário renderizado no repositório piloto
- [x] 4.2 Criar `modelos/repo-projeto/labels.json` e `scripts/aplicar-rotulos.sh` que cria ou atualiza os rótulos de D9 num repositório; verificar rodando no piloto e listando os rótulos
- [x] 4.3 Criar o workflow de CI KMP (`ci.yml`): Android e `shared` em Ubuntu, iOS em macOS só quando `iosApp/` ou `shared/` mudar, web e backend por caminho, com cache e upload de artefatos de teste; verificar com uma execução verde no piloto
- [x] 4.3.1 Incluir no job de backend um PostgreSQL como *service container*, aplicar todas as migrações num banco vazio e rodar os testes sobre ele; verificar com uma execução verde e outra com migração quebrada propositalmente ficando vermelha
- [x] 4.3.2 Incluir no CI a verificação de cobertura unitária ≥ 90% por módulo (Kover para `shared`, Android e backend Kotlin; `xccov` com script para iOS; thresholds do Vitest para web/Node), com exclusões num arquivo de configuração e o percentual no resumo da execução; verificar no piloto com um módulo a 90% ou mais (verde) e outro abaixo (vermelho)
- [x] 4.3.3 Incluir no CI os testes de captura de tela (Roborazzi no Android, `swift-snapshot-testing` no iOS, Playwright na web) nos estados principal, vazio, carregando e erro, com fontes, animações e data fixadas, referências versionadas da `main` e upload das capturas e diferenças; verificar no piloto que uma mudança proposital de cor aparece na diferença e que duas execuções sem mudança não geram diferença
- [x] 4.4 Garantir que o CI de branches de tarefa não alcança segredos de produção (environment `producao` restrito à `main`); verificar que um job de teste numa branch `agente/*` recebe acesso negado
- [x] 4.5 Criar `modelos/repo-projeto/AGENTS.md` (convenções do projeto para os agentes: módulos, comandos, como rodar testes) e `docs/novo-projeto.md` com o passo a passo de cadastro; verificar seguindo o passo a passo no piloto

## 5. Repositório piloto

- [x] 5.1 Criar `marciocobo/openbot-piloto` (público, sem publicação e sem dados reais) com esqueleto KMP (`shared`, `androidApp`, `iosApp`), web mínima e backend mínimo com PostgreSQL e uma migração inicial, proteção da `main` igual à do `hub` e acesso de push para `dev-agentes`; verificar CI verde na `main`
- [x] 5.2 Cadastrar o piloto em `projetos/registro.yaml` e validar com `scripts/validar-registro.py`

## 6. Fluxos do OpenBot

- [x] 6.1 Montar o fluxo `A. Spec → Plano` (gatilho conforme 1.5), com consulta ao `Arquiteto` e ao `UX` quando aplicável e o plano comentado na issue; exportar para `fluxos/` e verificar com uma issue `spec` no piloto, incluindo uma especificação incompleta e uma de repositório não cadastrado
- [x] 6.2 Montar o fluxo `B. Plano aprovado → Tarefas`; verificar que nada é criado antes de `plano-aprovado` e que, depois, as issues filhas têm tipo, área, dependências e critérios de aceite
- [ ] 6.3 Montar o fluxo `C. Entrega` (especialista ⇄ QA em ciclos com nota até 10, três ciclos seguidos com nota 10 sobre o mesmo commit para abrir o PR, histórico de notas comentado na issue, bloqueio após três ciclos sem a nota subir, revisão do `Arquiteto` quando aplicável, PR com capturas, nota e artefatos do CI, tempo limite por etapa); verificar com uma tarefa que recebe 10 no primeiro ciclo e outra que recebe nota menor, é corrigida e chega a 10
- [x] 6.5 Montar o fluxo `D. Despachante` (até `limite_paralelo` tarefas em andamento em todos os projetos, recontagem antes de iniciar, ordem por prioridade e chegada, dependências, entrada de `bug`/`fix` avulsos, liberação da vaga no PR aberto, bloqueio ou conclusão); verificar com quatro tarefas prontas que nunca há mais de duas em andamento e que a ordem é a esperada
- [x] 6.6 Montar o fluxo `E. Merge → QA pós-merge` para todos os projetos cadastrados, com o mesmo ciclo e a mesma nota do QA (aprovação só com três 10 seguidos, sobre a ponta atual da `main` que contém o merge; repetição pedida por comentário de um responsável), atualização das capturas de referência, rollback por PR e sem rollback de rollback; verificar provocando uma falha no piloto
- [ ] 6.7 Configurar os avisos: menção no GitHub ao solicitante e aos responsáveis (mudança de estado, plano aguardando, PR aberto, bloqueio, prioridade a confirmar, lembrete de PR esperando há mais de 4 horas) e Telegram só para o dono do time, sem gatilho de trabalho pelo Telegram; verificar o recebimento de cada tipo por uma conta de teste e no grupo `Openbot Dev`

- [x] 6.8 Montar o fluxo `F. Conectar repositório` (D13): diagnóstico somente leitura comentado item a item, PR de cadastro no `registro.yaml`, issue `spec` de adaptação no projeto com uma tarefa por `falta`, novo diagnóstico ao fim da adaptação e PR de ativação; exportar para `fluxos/` e verificar com um repositório já no padrão (cadastra como `ativo`), um sem CI e com cobertura baixa (cadastra `em-adaptacao` e gera tarefas), um com `main` desprotegida (para em `aguardando-usuario`) e um endereço fora do GitHub (recusado)
- [ ] 6.9.1 Incluir em todo fluxo disparado por issue, rótulo ou comentário a etapa de verificação de autor (D14): issue de conta não autorizada recebe comentário e não gera tarefa; `plano-aprovado` e `prioridade:alta` adicionados por solicitante são desfeitos com menção aos responsáveis; `/assumir` de responsável libera o pedido; verificar cada caso com três contas de teste (dono, responsável, solicitante) e uma não autorizada
- [ ] 6.9.2 Conferir a proteção da `main` conforme `publica_em_producao`: em projeto que publica, ruleset restringindo o merge aos responsáveis, sem *bypass* para o app `OpenBotGit`; em projeto sem produção (merge automático, 6.11), PR e CI exigidos, sem a restrição de atualização e sem *bypass* para o app; solicitantes com *triage* nos dois; incluir no diagnóstico do fluxo `F` a conferência do ruleset, do *bypass* e dos repositórios liberados no app; verificar que o solicitante não consegue fazer merge, que o responsável consegue, que o app não faz push direto na `main` e que, sem produção, o app só mescla PR com o CI verde
- [x] 6.5.1 Incluir no fluxo `D` o gatilho agendado a cada 15 minutos com a varredura de D3 (retomar uma vez tarefa `estado:em-andamento` sem execução do fluxo `C` e sem atividade há mais de 15 minutos; na segunda parada, `estado:bloqueado` com aviso) e conferir nos fluxos `C` e `D` o limite de 2 trocas de estado pelo bot por issue em 10 minutos; verificar no piloto provocando um evento descartado (pausar o fluxo `C`, marcar a tarefa e retomar o fluxo)
- [x] 6.5.2 Avisar só nas etapas de ação (D14, Avisos): o `Orquestrador` menciona os responsáveis só em plano para aprovar, bloqueio, pergunta, prioridade a confirmar, CI para reexecutar e decisão depois de rollback; PR de tarefa e de rollback com pedido de revisão aos responsáveis, sem `@` no corpo; resumo final e demais comentários sem `@`. Atualizar as instruções do `Orquestrador` e os fluxos `C` e `E` no OpenBot; verificar no piloto que o PR da próxima tarefa chega com pedido de revisão e sem menção nos ciclos de QA
- [x] 6.11 Merge automático em projetos sem produção (D14): `Orquestrador` mescla por squash o PR de tarefa com três 10 e o PR de rollback aprovado, com o CI verde; ruleset do piloto com 0 aprovações (PR, CI e squash mantidos); `conferir-projeto.sh` e `docs/novo-projeto.md` conforme `publica_em_producao`; instruções do `Orquestrador` e do `QA` e fluxos `C` e `E` no OpenBot; verificar no piloto com uma tarefa mesclada sozinha e o QA pós-merge disparado
- [ ] 6.9.3 Implementar no `Despachante` o rodízio entre projetos e o limite de metade das vagas por projeto quando houver disputa; verificar com tarefas de dois projetos na fila que a vaga livre vai para o projeto sem vaga
- [x] 6.9 Ajustar os fluxos `A` e `D` para respeitar a situação do projeto: `spec` em projeto `em-adaptacao` espera em `estado:aguardando-dependencia` e `bug` `prioridade:alta` entra na fila; verificar com uma spec e um bug abertos num projeto em adaptação
- [ ] 6.10 Escrever `docs/conectar-repositorio.md` (como pedir, o que o diagnóstico verifica, o que só o usuário resolve, quanto tempo leva) e verificar seguindo o documento numa conexão real do piloto

## 7. Testes de ponta a ponta no piloto

- [ ] 7.1 Rodar uma especificação completa com tela nova em Android, iOS e Web e uma API nova com tabela PostgreSQL: `UX` e `Backend/Dados` antes, apps depois, com Android e iOS em paralelo, PRs mesclados pelo usuário, especificação fechada como `estado:concluido`; registrar tempos e problemas em `docs/piloto.md`
- [ ] 7.2 Abrir um `bug` com `prioridade:alta` e um `fix` normal enquanto a especificação de 7.1 está na fila; verificar que o `bug` passa à frente sem interromper a tarefa em execução e que nunca há mais tarefas em `estado:em-andamento` do que o `limite_paralelo` (2)
- [ ] 7.3 Forçar os casos de exceção: duas tarefas liberando vaga no mesmo minuto (não pode passar de 2 em andamento), duas tarefas paralelas no mesmo repositório com conflito entre os PRs, três ciclos seguidos sem a nota subir, regressão visual em tela não alterada pela tarefa, CI vermelho, cobertura unitária abaixo de 90%, etapa travada por tempo limite, conflito com a `main` e tentativa de alterar arquivo de publicação; verificar o estado e o aviso de cada um
- [ ] 7.3.1 Simular o uso por várias pessoas no piloto e no segundo projeto (ao menos um responsável e dois solicitantes de teste por projeto): pedidos simultâneos, aprovação por solicitante recusada, prioridade alta desfeita e confirmada, merge recusado para solicitante; comparar com `docs/piloto.md` a espera por projeto e confirmar o rodízio
- [ ] 7.4 Conectar pelo fluxo `F` um segundo projeto de teste e colocar uma tarefa dele na fila junto com as do piloto; verificar que tarefas dos dois projetos rodam ao mesmo tempo, sem passar do limite
- [ ] 7.5 Medir CPU, memória (`docker stats`), tokens, minutos do Actions, tempo médio por tarefa e conflitos entre PRs durante 7.1 a 7.4 e registrar em `docs/piloto.md` a recomendação de modelos e de limite de paralelismo (manter 2 ou subir, e se o container precisa de mais recursos)

## 8. Migração e operação

- [ ] 8.1 Escrever `docs/como-usar.md` (por papel: solicitante abre spec e reporta bug; responsável aprova plano, confirma prioridade e mescla; dono do time conecta repositórios e altera papéis) e `docs/operacao.md` (pausar tudo, retomar os fluxos antigos, solução de problemas); verificar seguindo `como-usar.md` do zero numa issue nova
- [ ] 8.2 Conectar o `marciocobo/hub` pelo fluxo `F` (o diagnóstico deve detectar o `Deploy hub` e propor "publica em produção"), concluir a adaptação dele e rodar uma tarefa pequena pelo time novo, com autorização do usuário para o merge; verificar o QA pós-merge sem testes na produção
- [ ] 8.3 Com a confirmação do usuário, pausar os fluxos `1. Telegram → Dev → QA → PR` e `2. Merge na main → QA → rollback` e atualizar o README do repositório `Openbot`; verificar que só os fluxos novos estão ativos
- [ ] 8.4 Ao terminar a construção, voltar o ruleset `main exige PR` do `arquitetura-openbot` para 1 aprovação e a regra `update` do `proteger-main` (relaxados em 30/11/2026 para os PRs da construção; o `CODEOWNERS` mantém a revisão do dono no `projetos/registro.yaml`)

## Workflow follow-up

- Revisar e arquivar a change com `openspec archive estruturar-time-agentes-openbot` depois que o piloto e a migração forem aprovados pelo usuário.
- Conferir que as specs arquivadas em `openspec/specs/` refletem o comportamento final validado.
