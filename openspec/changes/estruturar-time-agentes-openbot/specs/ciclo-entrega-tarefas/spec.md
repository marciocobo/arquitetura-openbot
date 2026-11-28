# Spec Delta

## Purpose

Define o caminho padronizado de cada tarefa (feature, bug ou fix), da implementação pelo especialista até a verificação depois do merge, incluindo devolução pelo QA, bloqueio e rollback.

## ADDED Requirements

### Requirement: Implementação em branch da tarefa
O especialista da área SHALL criar a branch `agente/<numero-da-issue>-<resumo>` a partir da `main` atualizada, implementar a tarefa com testes unitários que mantenham a cobertura de cada módulo afetado em pelo menos 90% e fazer push somente dessa branch.

#### Scenario: Início de tarefa
- **WHEN** uma tarefa sem dependências pendentes é iniciada
- **THEN** o especialista cria a branch da tarefa, implementa, faz push e informa branch e commit na issue

#### Scenario: Entrega sem cobertura suficiente
- **WHEN** o especialista termina a implementação e a cobertura unitária de um módulo afetado está abaixo de 90%
- **THEN** ele escreve os testes que faltam antes de entregar ao `QA`

#### Scenario: Bug corrigido com teste de regressão
- **WHEN** a tarefa é do tipo `bug`
- **THEN** a entrega inclui um teste automatizado que falha antes da correção e passa depois

### Requirement: Ciclo de validação do QA
Em cada ciclo de validação, o `QA` SHALL testar exatamente o commit informado pelo especialista e SHALL executar as quatro verificações: comparação com a especificação, testes visuais, testes regressivos e conferência do CI (incluindo a cobertura unitária).

#### Scenario: Ciclo completo
- **WHEN** o especialista entrega um commit ao `QA`
- **THEN** o relatório do ciclo traz o resultado de cada uma das quatro verificações, o commit testado e o que ficou sem teste

#### Scenario: Commit mudou durante o teste
- **WHEN** a ponta da branch não é mais o commit testado
- **THEN** o ciclo é descartado e o `QA` valida o commit novo

### Requirement: Comparação com a especificação
O `QA` SHALL conferir cada critério de aceite da issue da tarefa e da especificação de origem, marcando cada um como atendido ou não atendido, com a evidência.

#### Scenario: Critério não atendido
- **WHEN** um critério de aceite da tarefa não é atendido pelo commit
- **THEN** o relatório lista o critério, o esperado, o obtido e os passos para reproduzir

### Requirement: Testes visuais
Em tarefas que alteram interface (`android`, `ios` ou `web`), o `QA` SHALL comparar as capturas de tela geradas pelo CI com a especificação de telas do `UX` e com as capturas de referência da `main`, cobrindo os estados principal, vazio, carregando e erro.

#### Scenario: Tela diferente da especificação de UX
- **WHEN** uma captura mostra layout, texto, cor ou estado diferente do especificado pelo `UX`
- **THEN** o relatório aponta a tela, o estado e a diferença, com a captura anexada

#### Scenario: Mudança visual não pedida
- **WHEN** a comparação com as capturas de referência da `main` mostra mudança em tela que a tarefa não deveria alterar
- **THEN** o relatório registra a mudança como regressão visual

### Requirement: Testes regressivos
O `QA` SHALL verificar que o que já funcionava continua funcionando, executando a suíte completa de testes do projeto e repetindo os fluxos principais das plataformas afetadas.

#### Scenario: Regressão encontrada
- **WHEN** um teste ou fluxo que passa na `main` falha no commit da tarefa
- **THEN** o relatório lista a regressão com os passos para reproduzir

### Requirement: Nota do ciclo de validação
Ao final de cada ciclo, o `QA` SHALL atribuir uma nota inteira de 0 a 10 e listar cada problema que impediu a nota 10; a nota 10 MUST ser dada somente quando todos os critérios de aceite foram atendidos, não há diferença visual nem regressão, e o CI está verde com cobertura unitária de pelo menos 90%.

#### Scenario: Nota 10
- **WHEN** as quatro verificações do ciclo não encontram nenhum problema
- **THEN** o `QA` atribui nota 10 e a situação é `aprovado`

#### Scenario: Nota menor que 10
- **WHEN** o ciclo encontra qualquer problema, mesmo pequeno
- **THEN** o `QA` atribui nota menor que 10, a situação é `reprovado` e cada problema aparece no relatório

#### Scenario: Não foi possível testar
- **WHEN** o `QA` não consegue executar alguma das verificações (falta de acesso, ferramenta, captura ou commit)
- **THEN** o ciclo fica sem nota, a situação é `bloqueado` e o motivo é informado

### Requirement: Devolução até a nota 10
Quando a nota for menor que 10, a tarefa SHALL voltar ao especialista com o relatório do ciclo e, depois da correção, SHALL passar por um novo ciclo completo de validação, repetindo até a nota 10, sem limite fixo de ciclos.

#### Scenario: Correção e novo ciclo
- **WHEN** o `QA` dá nota 7 e o especialista entrega a correção
- **THEN** o `QA` executa de novo as quatro verificações sobre o novo commit e atribui uma nova nota

#### Scenario: Histórico de notas
- **WHEN** uma tarefa passa por vários ciclos
- **THEN** a issue da tarefa mostra a nota, o commit e o relatório de cada ciclo, em ordem

### Requirement: Ciclo sem progresso
O sistema SHALL avisar os responsáveis do projeto e marcar a tarefa como `bloqueado` quando a nota não aumentar em três ciclos seguidos.

#### Scenario: Nota estagnada
- **WHEN** três ciclos seguidos terminam com nota igual ou menor que a do ciclo anterior a eles
- **THEN** a tarefa vai para `estado:bloqueado` e os responsáveis recebem o histórico de notas e relatórios para decidir

### Requirement: PR e merge por um responsável
Somente depois da nota 10 do `QA`, o sistema SHALL abrir um PR da branch da tarefa para a `main`, vinculado à issue, com resumo, nota, histórico de ciclos, capturas de tela e pendências, mencionando os responsáveis; o merge MUST ser feito somente por um responsável, conforme a spec `pessoas-permissoes`.

#### Scenario: PR aberto
- **WHEN** o `QA` atribui nota 10 à tarefa
- **THEN** um PR é aberto, a tarefa vai para `estado:pr-aberto` e os responsáveis e o solicitante são mencionados

#### Scenario: Nota 9
- **WHEN** a nota do último ciclo é 9
- **THEN** nenhum PR é aberto e a tarefa volta ao especialista

### Requirement: Revisão técnica do Arquiteto
O `Arquiteto` SHALL revisar, antes do PR, as tarefas que alterem contratos de API, modelo de dados, dependências ou estrutura de módulos, e SHALL registrar parecer `ok` ou `ajustar` na issue.

#### Scenario: Mudança de contrato de API
- **WHEN** a tarefa altera um contrato de API usado pelos apps
- **THEN** o PR só é aberto depois do parecer `ok` do `Arquiteto`

### Requirement: QA pós-merge e rollback
Depois do merge, o `QA` SHALL executar na `main` um ciclo de validação com as mesmas verificações e a mesma nota; a `main` só é aprovada com nota 10, e com nota menor o sistema SHALL preparar um PR de rollback para um responsável mesclar, sem reverter a `main` diretamente.

#### Scenario: Main aprovada
- **WHEN** o QA pós-merge dá nota 10 à `main`
- **THEN** a tarefa vai para `estado:concluido` e a issue é fechada

#### Scenario: Main reprovada
- **WHEN** o QA pós-merge dá nota menor que 10 à `main` por causa do PR mesclado
- **THEN** um PR de rollback é aberto e os responsáveis são avisados

#### Scenario: Merge de rollback
- **WHEN** o PR mesclado já é um rollback
- **THEN** nenhum novo rollback automático é preparado e os responsáveis são avisados se a `main` continuar reprovada
