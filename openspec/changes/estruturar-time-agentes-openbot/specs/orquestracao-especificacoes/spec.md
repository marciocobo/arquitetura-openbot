# Spec Delta

## Purpose

Define como uma especificação enviada por um solicitante ou responsável em uma GitHub Issue vira um plano aprovado, um conjunto de tarefas e um acompanhamento de estado até a conclusão, sob coordenação do `Orquestrador`.

## ADDED Requirements

### Requirement: Entrada por issue de especificação
O sistema SHALL iniciar o planejamento quando uma issue com o rótulo `spec` for aberta, ou receber esse rótulo, em um repositório cadastrado, por uma conta autorizada conforme a spec `pessoas-permissoes`.

#### Scenario: Nova especificação
- **WHEN** um solicitante abre uma issue com o rótulo `spec` em um projeto cadastrado
- **THEN** o `Orquestrador` comenta que recebeu a especificação e a marca com `estado:triagem`

#### Scenario: Issue sem rótulo spec
- **WHEN** uma issue é aberta sem o rótulo `spec`
- **THEN** nenhum planejamento é iniciado

### Requirement: Triagem de especificação incompleta
O `Orquestrador` MUST verificar se a especificação tem objetivo, plataformas afetadas e critérios de aceite, e MUST pedir o que falta antes de planejar.

#### Scenario: Especificação sem critérios de aceite
- **WHEN** a especificação não traz critérios de aceite
- **THEN** o `Orquestrador` comenta perguntando o que falta, marca `estado:aguardando-usuario` e não cria plano

### Requirement: Plano com apoio do Arquiteto e do UX
O `Orquestrador` SHALL produzir um plano com a lista de tarefas (título, tipo `feature`, `bug` ou `fix`, área, dependências e critérios de aceite), consultando o `Arquiteto` em mudanças de arquitetura, dados ou integração e o `UX` em mudanças de interface.

#### Scenario: Especificação com tela nova
- **WHEN** a especificação inclui uma tela nova no app
- **THEN** o plano contém uma tarefa de `UX` que precede as tarefas de `Android` e `iOS` dessa tela

#### Scenario: Especificação que muda o modelo de dados
- **WHEN** a especificação exige uma nova entidade persistida
- **THEN** o plano contém um ADR ou parecer do `Arquiteto` e uma tarefa de `Backend/Dados` que precede as tarefas que consomem a entidade

### Requirement: Aprovação do plano por um responsável
O sistema MUST publicar o plano como comentário na issue de especificação, mencionando os responsáveis do projeto, e MUST NOT criar tarefas nem branches antes de um responsável aprovar o plano adicionando o rótulo `plano-aprovado`.

#### Scenario: Plano aprovado
- **WHEN** um responsável do projeto adiciona `plano-aprovado` à issue de especificação
- **THEN** o `Orquestrador` cria uma issue filha por tarefa, vinculada à especificação, coloca as tarefas na fila e marca a especificação com `estado:em-andamento`

#### Scenario: Usuário pede ajuste no plano
- **WHEN** o solicitante ou um responsável comenta pedindo mudanças sem adicionar `plano-aprovado`
- **THEN** o `Orquestrador` publica um plano revisado e continua esperando a aprovação

### Requirement: Acompanhamento de estado
O sistema SHALL manter o estado de cada especificação e tarefa em rótulos `estado:*` e SHALL atualizar na issue de especificação um resumo com a situação de todas as tarefas.

#### Scenario: Tarefa muda de estado
- **WHEN** uma tarefa passa de `estado:em-andamento` para `estado:pr-aberto`
- **THEN** o resumo da especificação mostra a tarefa com o link do PR

#### Scenario: Todas as tarefas concluídas
- **WHEN** todas as tarefas da especificação foram mescladas e aprovadas no QA pós-merge
- **THEN** a especificação é marcada `estado:concluido`, recebe um resumo final e é fechada

### Requirement: Avisos sobre a especificação
O sistema SHALL avisar o solicitante e os responsáveis no GitHub, e o dono do time no Telegram, quando houver plano esperando aprovação, PR esperando merge, tarefa bloqueada ou especificação concluída, sem iniciar trabalho a partir de mensagens do Telegram. No GitHub, a menção e o pedido de revisão seguem a regra de avisos só nas etapas de ação da spec `pessoas-permissoes`: a especificação concluída recebe o resumo final sem menção aos responsáveis.

#### Scenario: Especificação concluída
- **WHEN** a última tarefa de uma especificação pedida por um responsável é concluída
- **THEN** o resumo final é comentado na especificação com os nomes sem `@`, e ela é fechada sem gerar menção

#### Scenario: Tarefa bloqueada
- **WHEN** uma tarefa entra em `estado:bloqueado`
- **THEN** o solicitante e os responsáveis são mencionados na issue com o motivo do bloqueio, e o dono do time recebe o link no Telegram

### Requirement: Bugs e correções avulsos
O sistema SHALL aceitar issues com rótulo `bug` ou `fix` em projetos cadastrados como tarefas de uma única etapa, que passam pela triagem do `Orquestrador` e seguem o ciclo de entrega sem exigir aprovação de plano.

#### Scenario: Bug reportado
- **WHEN** um solicitante abre uma issue com rótulo `bug`, passos para reproduzir e resultado esperado
- **THEN** o `Orquestrador` atribui a área e inicia o ciclo de entrega dessa tarefa

#### Scenario: Bug sem passos para reproduzir
- **WHEN** a issue de bug não traz passos ou resultado esperado
- **THEN** o `Orquestrador` pede as informações e marca `estado:aguardando-usuario`
