# Spec Delta

## Purpose

Define como as tarefas de uma ou mais especificações, inclusive de projetos diferentes, são executadas a partir de uma fila única, com até um número limitado de tarefas em paralelo, respeitando dependências, prioridade e o isolamento entre elas.

## ADDED Requirements

### Requirement: Limite de tarefas em paralelo
O sistema MUST executar ao mesmo tempo no máximo o número de tarefas definido no limite de paralelismo, considerando todos os projetos cadastrados; o limite SHALL ser configurável e ter valor padrão 2.

#### Scenario: Duas vagas livres
- **WHEN** há três tarefas prontas, nenhuma em execução e o limite é 2
- **THEN** duas tarefas começam ao mesmo tempo e a terceira fica em `estado:na-fila`

#### Scenario: Tarefas de projetos diferentes
- **WHEN** há uma tarefa em execução no projeto A, uma vaga livre e uma tarefa pronta no projeto B
- **THEN** a tarefa do projeto B começa sem esperar a do projeto A

#### Scenario: Limite alterado
- **WHEN** o usuário muda o limite de 2 para 3
- **THEN** a próxima tarefa da fila começa assim que houver três vagas ou menos ocupadas, sem interromper as tarefas em execução

### Requirement: Ordem da fila
O sistema SHALL escolher a próxima tarefa entre as prontas por prioridade (`prioridade:alta`, confirmada por um responsável, antes de `prioridade:normal`) e, na mesma prioridade, por rodízio entre projetos, começando pelo projeto que está há mais tempo sem iniciar tarefa; dentro do mesmo projeto, pela ordem de entrada na fila.

#### Scenario: Bug de prioridade alta
- **WHEN** as duas vagas estão ocupadas, há tarefas normais na fila e entra um `bug` com `prioridade:alta`
- **THEN** o `bug` é a próxima tarefa a começar quando uma vaga for liberada, sem interromper as tarefas em execução

#### Scenario: Rodízio entre projetos
- **WHEN** há uma vaga livre, três tarefas normais do `app-entregas` e uma do `portal-clientes` na fila, e o `app-entregas` iniciou a tarefa mais recente
- **THEN** a tarefa do `portal-clientes` começa, mesmo tendo entrado na fila depois

### Requirement: Uso justo das vagas
Enquanto houver tarefa pronta de outro projeto esperando, um mesmo projeto MUST NOT ocupar mais da metade das vagas (arredondando para cima), exceto com tarefas de `prioridade:alta`.

#### Scenario: Projeto já ocupa uma das duas vagas
- **WHEN** o limite é 2, o `app-entregas` ocupa uma vaga, a outra fica livre e há tarefas prontas do `app-entregas` e do `hub`
- **THEN** a vaga livre vai para a tarefa do `hub`

#### Scenario: Só um projeto com tarefas prontas
- **WHEN** o limite é 2 e só o `app-entregas` tem tarefas prontas
- **THEN** o `app-entregas` pode ocupar as duas vagas

### Requirement: Liberação da vaga
O sistema SHALL liberar a vaga de uma tarefa e iniciar a próxima da fila quando essa tarefa chegar a `estado:pr-aberto`, `estado:bloqueado` ou `estado:concluido`.

#### Scenario: PR aberto libera a vaga
- **WHEN** uma das tarefas em execução abre o PR e fica esperando o merge do usuário
- **THEN** a próxima tarefa pronta da fila começa na vaga liberada

### Requirement: Nunca acima do limite
O sistema MUST NOT ter mais tarefas em `estado:em-andamento` do que o limite, mesmo quando duas vagas forem liberadas ou dois eventos chegarem ao mesmo tempo.

#### Scenario: Eventos simultâneos
- **WHEN** duas tarefas abrem PR no mesmo minuto e o despacho é disparado duas vezes
- **THEN** o total de tarefas em `estado:em-andamento` continua no máximo igual ao limite, e qualquer tarefa iniciada além dele volta para `estado:na-fila`

### Requirement: Dependências entre tarefas
O sistema MUST NOT iniciar uma tarefa enquanto alguma tarefa da qual ela depende não tiver o PR mesclado e aprovado no QA pós-merge.

#### Scenario: Tarefa dependente
- **WHEN** a tarefa `iOS` de uma tela depende da tarefa `Backend/Dados` da API e há vaga livre
- **THEN** a tarefa `iOS` fica em `estado:aguardando-dependencia` e a vaga vai para outra tarefa pronta

### Requirement: Isolamento entre tarefas
Cada tarefa em execução SHALL usar um clone de trabalho, uma branch e uma pasta exclusivos, criados a partir da `main` atualizada quando a tarefa começa, e nenhuma tarefa MUST alterar a pasta ou a branch de outra.

#### Scenario: Duas tarefas no mesmo repositório
- **WHEN** duas tarefas do mesmo repositório executam ao mesmo tempo
- **THEN** cada uma trabalha no próprio clone e na própria branch, e os commits de uma não aparecem na branch da outra

### Requirement: Tarefas que mexem na mesma área
O `Orquestrador` SHALL criar dependência entre tarefas de um mesmo plano que alterem os mesmos módulos ou arquivos, para que elas não executem em paralelo.

#### Scenario: Duas tarefas no módulo compartilhado
- **WHEN** um plano tem duas tarefas que alteram o mesmo módulo `shared`
- **THEN** a segunda depende da primeira e só começa depois do merge dela

### Requirement: Conflito com a main
Quando o PR de uma tarefa entrar em conflito com a `main`, a resolução SHALL voltar à fila como tarefa de `prioridade:alta` para o mesmo especialista, e o ciclo SHALL passar de novo pelo QA.

#### Scenario: PR com conflito
- **WHEN** o merge de outra tarefa deixa um PR aberto com conflito
- **THEN** a resolução do conflito entra na fila como prioridade alta, e o `QA` valida o novo commit

### Requirement: Tarefa travada
O sistema SHALL marcar como `bloqueado`, liberar a vaga e avisar o usuário quando uma etapa de agente ficar sem resposta além do tempo limite configurado, com padrão de 60 minutos.

#### Scenario: Etapa sem resposta
- **WHEN** uma etapa de agente passa do tempo limite sem resposta
- **THEN** a tarefa vai para `estado:bloqueado`, o usuário é avisado e a próxima tarefa da fila começa na vaga liberada

### Requirement: Tarefa parada por evento perdido
O sistema SHALL verificar a cada 15 minutos as tarefas em `estado:em-andamento` e retomar uma vez a tarefa que estiver sem execução de entrega aberta e sem atividade há mais de 15 minutos; se a tarefa parar de novo, SHALL marcá-la como `bloqueado` e avisar os responsáveis.

#### Scenario: Evento descartado
- **WHEN** uma tarefa está em `estado:em-andamento` há 20 minutos sem execução de entrega aberta, porque o evento que a iniciaria foi descartado
- **THEN** a varredura retoma a entrega dessa tarefa e registra a retomada na issue

#### Scenario: Parada repetida
- **WHEN** uma tarefa já retomada pela varredura para de novo sem execução aberta
- **THEN** a tarefa vai para `estado:bloqueado`, a vaga é liberada e os responsáveis são avisados

### Requirement: Trocas de estado feitas pelo bot
O sistema SHALL fazer no máximo 2 trocas de rótulo de estado numa mesma issue em 10 minutos pelos fluxos e agentes, e SHALL manter os ciclos de validação de uma tarefa dentro de uma única execução de entrega, sem trocar rótulos a cada ciclo.

#### Scenario: Ciclos rápidos do QA
- **WHEN** uma tarefa passa por três ciclos de validação em 8 minutos
- **THEN** os ciclos são registrados por comentário na issue e o rótulo de estado só muda quando a tarefa abre o PR ou é bloqueada
