# Spec Delta

## Purpose

Define quem pode pedir trabalho ao time de agentes, quem decide em cada projeto (aprovar plano, fazer merge, definir prioridade) e como cada pessoa é avisada, quando várias pessoas usam o mesmo time em projetos diferentes.

## ADDED Requirements

### Requirement: Papéis de pessoas por projeto
O registro de cada projeto SHALL listar, por conta do GitHub, os `responsaveis` e os `solicitantes`; o dono do time (o usuário que administra o OpenBot) SHALL ser tratado como responsável em todos os projetos.

#### Scenario: Projeto com papéis definidos
- **WHEN** um projeto é cadastrado com Ana como responsável e Carla como solicitante
- **THEN** Ana pode solicitar e decidir no projeto, e Carla pode apenas solicitar

#### Scenario: Projeto sem responsável
- **WHEN** um projeto é cadastrado sem nenhum responsável
- **THEN** o dono do time é o único responsável do projeto

### Requirement: Quem pode pedir trabalho
O sistema MUST iniciar triagem somente para issues `spec`, `bug` ou `fix` abertas por um solicitante ou responsável do projeto; issues de outras contas MUST NOT disparar planejamento nem tarefas.

#### Scenario: Issue de pessoa não autorizada
- **WHEN** uma conta que não é solicitante nem responsável abre uma issue `bug` no projeto
- **THEN** o `Orquestrador` comenta que a conta não está autorizada a pedir trabalho ao time, indica o responsável do projeto e não cria tarefas

#### Scenario: Responsável assume o pedido
- **WHEN** um responsável comenta `/assumir` numa issue aberta por conta não autorizada
- **THEN** a issue passa pela triagem como se tivesse sido aberta pelo responsável

### Requirement: Quem aprova o plano
O sistema MUST aceitar o rótulo `plano-aprovado` somente quando adicionado por um responsável do projeto; quando adicionado por outra conta, o `Orquestrador` SHALL remover o rótulo e avisar os responsáveis.

#### Scenario: Solicitante tenta aprovar o próprio plano
- **WHEN** Carla, solicitante, adiciona `plano-aprovado` à especificação que abriu
- **THEN** o rótulo é removido, nenhuma tarefa é criada e Ana, responsável, recebe uma menção pedindo a aprovação

### Requirement: Quem faz o merge
O merge de PRs do time na `main` MUST ser feito por responsáveis do projeto e, em projetos que publicam em produção, somente pelo dono do time; essa restrição SHALL ser garantida pela proteção da `main` no GitHub e conferida no diagnóstico. Em projetos que não publicam em produção, o `Orquestrador` SHALL mesclar sozinho o PR de tarefa aprovado pelo `QA` e o PR de rollback aprovado, com o CI verde.

#### Scenario: Merge automático num projeto sem produção
- **WHEN** uma tarefa do piloto, que não publica em produção, recebe três 10 seguidos do `QA` e o PR tem o CI verde
- **THEN** o `Orquestrador` mescla o PR por squash sem esperar um responsável, e o QA pós-merge começa

#### Scenario: Plano continua com o responsável
- **WHEN** o plano de uma especificação do piloto fica pronto
- **THEN** as tarefas só são criadas depois que um responsável adiciona `plano-aprovado`

#### Scenario: Merge num projeto comum
- **WHEN** Fábio, responsável do `portal-clientes`, faz o merge de um PR do time
- **THEN** o merge é aceito e o QA pós-merge começa

#### Scenario: Merge num projeto que publica
- **WHEN** um responsável que não é o dono do time tenta fazer o merge no `hub`, marcado como "publica em produção"
- **THEN** o GitHub recusa o merge, e o PR continua esperando o dono do time; o `Orquestrador` não tenta mesclar

#### Scenario: Proteção que não restringe o merge
- **WHEN** o diagnóstico encontra uma `main` em que solicitantes conseguem fazer merge
- **THEN** o item de proteção da `main` aparece como `falta` e o projeto não fica `ativo`

### Requirement: Quem define prioridade alta
O sistema SHALL considerar `prioridade:alta` somente quando definida por um responsável; quando outra conta definir, o `Orquestrador` SHALL trocar o rótulo por `prioridade:normal` e pedir a decisão dos responsáveis.

#### Scenario: Solicitante marca o próprio bug como alta
- **WHEN** Bruno, solicitante, abre um bug com `prioridade:alta`
- **THEN** o bug entra na fila como `prioridade:normal` e Fábio, responsável, recebe uma menção para confirmar ou não a prioridade alta

#### Scenario: Responsável confirma a prioridade
- **WHEN** Fábio adiciona `prioridade:alta` ao bug de Bruno
- **THEN** o bug passa à frente das tarefas normais na fila

### Requirement: Avisos para cada pessoa
O sistema SHALL avisar cada pessoa no GitHub só nas etapas em que ela precisa agir: os responsáveis por menção quando houver plano para aprovar, bloqueio, pergunta, prioridade a confirmar, CI para reexecutar ou decisão após rollback, e por pedido de revisão no PR esperando merge; o autor do pedido que não é responsável, por menção nas mudanças de estado do seu pedido. Os demais comentários do time MUST NOT mencionar os responsáveis. O Telegram SHALL continuar com os avisos do dono do time.

#### Scenario: PR pronto para merge
- **WHEN** uma tarefa do `app-entregas` chega a `estado:pr-aberto`
- **THEN** o PR pede revisão a Ana, responsável, e a issue de origem menciona a pessoa que pediu, que não é responsável

#### Scenario: Ciclo de QA sem menção
- **WHEN** o `QA` comenta um ciclo com nota 9 numa tarefa pedida por Ana, responsável
- **THEN** o comentário não menciona Ana e não gera e-mail para ela

#### Scenario: Aviso do dono do time
- **WHEN** um PR do `hub`, que publica em produção, fica esperando merge
- **THEN** o dono do time recebe o aviso no Telegram e o pedido de revisão no PR

### Requirement: Mudança de papéis
Responsáveis e solicitantes SHALL ser alterados somente por PR no registro de projetos, mesclado pelo dono do time, e as novas permissões SHALL valer para eventos recebidos depois do merge.

#### Scenario: Nova solicitante
- **WHEN** o dono do time mescla um PR que adiciona Elisa como solicitante do `app-entregas`
- **THEN** as issues que Elisa abrir no `app-entregas` a partir dali passam pela triagem
