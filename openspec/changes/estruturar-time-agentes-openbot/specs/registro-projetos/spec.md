# Spec Delta

## Purpose

Define quais projetos o time de agentes atende e quais informações de cada projeto os agentes usam para planejar, implementar, validar e publicar com segurança.

## ADDED Requirements

### Requirement: Cadastro de projeto
O sistema SHALL manter um registro com um item por projeto atendido, contendo pelo menos: identificador, repositório GitHub, plataformas (`android`, `ios`, `web`, `backend`), stack, comandos de verificação por plataforma, se o merge na `main` publica em produção, a situação (`em-adaptacao` ou `ativo`), os responsáveis e os solicitantes.

#### Scenario: Projeto cadastrado com todos os campos
- **WHEN** o usuário cadastra um projeto com repositório, plataformas, stack e regra de publicação
- **THEN** o projeto passa a constar no registro e fica disponível para receber especificações

#### Scenario: Cadastro incompleto
- **WHEN** um item do registro não informa o repositório ou as plataformas
- **THEN** o sistema trata o projeto como não cadastrado e indica o campo que falta

### Requirement: Pedido de conexão de repositório
O sistema SHALL aceitar pedidos de conexão de qualquer repositório GitHub por uma issue com o rótulo `conectar-repo` aberta pelo dono do time neste repositório de arquitetura, contendo o endereço do repositório e, opcionalmente, plataformas, stack e se o merge na `main` publica em produção.

#### Scenario: Pedido de conexão válido
- **WHEN** o dono do time abre uma issue `conectar-repo` com o endereço de um repositório GitHub
- **THEN** o `Orquestrador` comenta que recebeu o pedido e inicia o diagnóstico

#### Scenario: Repositório fora do GitHub
- **WHEN** o endereço informado não é de um repositório GitHub
- **THEN** o `Orquestrador` responde que só repositórios GitHub são aceitos e fecha o pedido sem cadastrar

### Requirement: Diagnóstico do repositório
Antes de cadastrar, o `Orquestrador`, com apoio do `Arquiteto`, SHALL diagnosticar o repositório sem alterá-lo, verificando: acesso de push da conta dos agentes, proteção da `main`, stack e plataformas detectadas, existência e resultado do CI, cobertura unitária por módulo, capturas de tela de referência, banco de dados do backend, modelos de issue e rótulos, e workflows que publicam a partir da `main`.

#### Scenario: Diagnóstico publicado
- **WHEN** o diagnóstico termina
- **THEN** o pedido de conexão recebe um comentário com cada item como `ok`, `falta` ou `não se aplica`, com a evidência de cada um

#### Scenario: Sem acesso ao repositório
- **WHEN** a conta dos agentes não consegue ler ou fazer push no repositório
- **THEN** o diagnóstico para, o pedido fica em `estado:aguardando-usuario` e o comentário explica qual acesso conceder, sem pedir credenciais

#### Scenario: Repositório privado sem proteção possível
- **WHEN** o repositório é privado e a conta dona não tem plano que permita ruleset ou proteção de branch
- **THEN** o item de proteção da `main` aparece como `falta`, com a explicação de que é preciso tornar o repositório público ou mudar o plano da conta

#### Scenario: Main sem proteção
- **WHEN** a `main` do repositório aceita push direto da conta dos agentes
- **THEN** o item aparece como `falta`, e o projeto não pode ser cadastrado até o dono do time proteger a `main`

#### Scenario: Publicação detectada
- **WHEN** o repositório tem workflow que publica a partir da `main`
- **THEN** o diagnóstico propõe marcar o projeto como "publica em produção", mesmo que o pedido não informe

### Requirement: Cadastro pelo dono do time
O `Orquestrador` SHALL propor o cadastro por um PR que adiciona o projeto ao registro com os dados do diagnóstico e com os responsáveis e solicitantes informados no pedido, e o projeto MUST passar a constar no registro somente depois do merge desse PR pelo dono do time.

#### Scenario: Cadastro aprovado
- **WHEN** o dono do time mescla o PR de cadastro
- **THEN** o projeto passa a constar no registro e o pedido de conexão é atualizado com o link do cadastro

### Requirement: Projeto em adaptação
Um projeto cadastrado com itens `falta` no diagnóstico SHALL ficar na situação `em-adaptacao`; o `Orquestrador` SHALL criar no repositório do projeto uma especificação de adaptação com uma tarefa por item que falta, sujeita à aprovação de plano, e MUST NOT planejar outras especificações do projeto enquanto a adaptação não terminar.

#### Scenario: Projeto sem CI
- **WHEN** o diagnóstico de um projeto cadastrado mostra CI ausente e cobertura desconhecida
- **THEN** a especificação de adaptação inclui as tarefas de criar o CI do padrão e de levar a cobertura unitária dos módulos a pelo menos 90%

#### Scenario: Especificação durante a adaptação
- **WHEN** um solicitante abre uma issue `spec` num projeto `em-adaptacao`
- **THEN** o `Orquestrador` comenta que o projeto está em adaptação, mantém a issue em `estado:aguardando-dependencia` e a planeja quando o projeto ficar `ativo`

#### Scenario: Bug comum durante a adaptação
- **WHEN** um solicitante abre um `bug` sem prioridade alta ou um `fix` num projeto `em-adaptacao`
- **THEN** o `Orquestrador` comenta que o pedido espera o fim da adaptação e o mantém em `estado:aguardando-dependencia` até o projeto ficar `ativo`

#### Scenario: Bug urgente durante a adaptação
- **WHEN** um responsável abre um `bug` com `prioridade:alta` num projeto `em-adaptacao`
- **THEN** o bug entra na fila normalmente, e o `QA` avalia só as verificações que o projeto já suporta, informando no relatório as que faltam

### Requirement: Ativação do projeto
Quando todas as tarefas de adaptação forem concluídas, o `Orquestrador` SHALL repetir o diagnóstico e SHALL mudar o projeto para `ativo` somente se todos os itens estiverem `ok` ou `não se aplica`.

#### Scenario: Diagnóstico final sem pendências
- **WHEN** o novo diagnóstico não tem nenhum item `falta`
- **THEN** o projeto passa a `ativo` e as especificações em espera são planejadas

#### Scenario: Pendência no diagnóstico final
- **WHEN** o novo diagnóstico ainda mostra um item `falta`
- **THEN** o `Orquestrador` cria uma tarefa de adaptação para o item e o projeto continua `em-adaptacao`

### Requirement: Pedido de projeto não cadastrado
O sistema MUST recusar o planejamento de especificações abertas em repositórios que não constam no registro, sem alterar nenhum código.

#### Scenario: Especificação em repositório desconhecido
- **WHEN** uma issue de especificação é aberta em um repositório ausente do registro
- **THEN** o `Orquestrador` comenta na issue que o projeto não está cadastrado e como pedir a conexão, marca a issue como bloqueada e não cria tarefas nem branches

### Requirement: Stack padrão e exceções por projeto
O sistema SHALL usar Kotlin Multiplatform com Compose Multiplatform como stack mobile padrão, e SHALL usar outra stack apenas quando o registro do projeto a indicar com referência a um ADR aprovado.

#### Scenario: Projeto mobile sem stack informada
- **WHEN** um projeto com plataformas `android` e `ios` é cadastrado sem stack
- **THEN** o time assume Kotlin Multiplatform com Compose Multiplatform

#### Scenario: Projeto com stack diferente
- **WHEN** o registro indica outra stack e referencia um ADR
- **THEN** os agentes seguem a stack do registro e o ADR referenciado

### Requirement: Banco de dados PostgreSQL
O sistema SHALL usar PostgreSQL como banco de dados do backend de todos os projetos cadastrados que tenham a plataforma `backend`.

#### Scenario: Projeto com backend
- **WHEN** um projeto com plataforma `backend` é cadastrado
- **THEN** o modelo de dados, as migrações e os testes do backend usam PostgreSQL

#### Scenario: Plano propõe outro banco
- **WHEN** uma tarefa ou ADR propõe trocar o banco do backend por outro
- **THEN** o `Orquestrador` não cria a tarefa e pede decisão do dono do time na issue

### Requirement: Projeto que publica em produção
O sistema MUST identificar os projetos cujo merge na `main` publica em produção e MUST impedir que agentes façam testes, push ou merge na `main` desses projetos.

#### Scenario: QA pós-merge em projeto que publica
- **WHEN** um PR é mesclado em um projeto marcado como "publica em produção"
- **THEN** o QA pós-merge testa somente em ambiente de teste ou de forma somente leitura, sem dados reais e sem alterar a `main`
