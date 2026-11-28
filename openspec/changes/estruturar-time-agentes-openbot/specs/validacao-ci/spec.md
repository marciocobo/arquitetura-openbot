# Spec Delta

## Purpose

Define a validação automática de build e testes de cada plataforma no GitHub Actions e como esse resultado entra nas decisões do QA e do orquestrador.

## ADDED Requirements

### Requirement: CI por plataforma
Cada projeto cadastrado SHALL ter CI no GitHub Actions que, a cada push em branch de tarefa e em PR, compila e roda os testes de cada plataforma cadastrada: `android`, `web` e `backend` em runner Linux, e `ios` em runner macOS.

#### Scenario: Push em tarefa iOS
- **WHEN** o agente `iOS` faz push na branch da tarefa
- **THEN** o CI compila o app iOS e roda os testes em runner macOS e publica o resultado no commit

#### Scenario: Plataforma não afetada
- **WHEN** o push altera apenas arquivos de uma plataforma
- **THEN** o CI pode pular as plataformas não afetadas, sem pular o módulo compartilhado quando ele mudar

### Requirement: Testes de backend com PostgreSQL real
O CI SHALL rodar os testes do backend e as migrações contra uma instância PostgreSQL descartável, criada na própria execução e preenchida só com dados fictícios.

#### Scenario: Nova migração
- **WHEN** uma tarefa de `Backend/Dados` adiciona uma migração
- **THEN** o CI aplica todas as migrações num PostgreSQL vazio e roda os testes do backend sobre ele

#### Scenario: Migração com falha
- **WHEN** uma migração falha ao ser aplicada no PostgreSQL do CI
- **THEN** o CI fica vermelho e o `QA` reprova a tarefa

### Requirement: Cobertura mínima de testes unitários
O CI MUST medir a cobertura de linhas dos testes unitários de cada módulo de código afetado, de back (`backend`) e de front (`android`, `ios`, `web` e o módulo compartilhado `shared`), e MUST falhar quando a cobertura de algum desses módulos for menor que 90%.

#### Scenario: Cobertura acima do mínimo
- **WHEN** os testes unitários do módulo `web` cobrem 92% das linhas
- **THEN** a verificação de cobertura do módulo passa e o percentual aparece no resultado do CI

#### Scenario: Cobertura abaixo do mínimo
- **WHEN** uma tarefa de `Android` deixa a cobertura unitária do módulo em 87%
- **THEN** o CI fica vermelho indicando o módulo, o percentual medido e o mínimo de 90%

#### Scenario: Testes de integração não contam
- **WHEN** um módulo só atinge 90% somando testes de integração ou de interface
- **THEN** a verificação considera apenas os testes unitários e falha

### Requirement: Exclusões de cobertura declaradas
O CI SHALL excluir da medição apenas o código listado na configuração de exclusões do projeto (código gerado, previews de interface e pontos de entrada sem lógica), e cada exclusão MUST ter justificativa aprovada pelo `Arquiteto`.

#### Scenario: Arquivo excluído sem justificativa
- **WHEN** uma tarefa adiciona um arquivo com lógica à lista de exclusões sem justificativa
- **THEN** o `Arquiteto` registra parecer `ajustar` e o PR não é aberto

### Requirement: CI como condição para aprovação
O `QA` MUST NOT aprovar uma tarefa cujo commit testado não tenha o CI concluído com sucesso em todas as plataformas afetadas.

#### Scenario: CI vermelho
- **WHEN** o CI do commit falha em alguma plataforma afetada
- **THEN** o `QA` responde `reprovado` com o link da execução e o trecho do erro

#### Scenario: Cobertura unitária abaixo de 90%
- **WHEN** o CI do commit passa nos testes mas a cobertura unitária de um módulo afetado está abaixo de 90%
- **THEN** o `QA` responde `reprovado` informando o módulo e o percentual

#### Scenario: CI indisponível
- **WHEN** o CI não roda ou não termina dentro do tempo limite
- **THEN** o `QA` responde `bloqueado` e informa o motivo

### Requirement: Capturas de tela para teste visual
Em projetos com interface, o CI SHALL gerar, a cada push em branch de tarefa e na `main`, capturas de tela das telas afetadas nos estados principal, vazio, carregando e erro, para Android, iOS e web, e SHALL comparar cada captura com a referência da `main`, publicando as capturas e as diferenças na execução.

#### Scenario: Tarefa altera uma tela
- **WHEN** uma tarefa de `Android` altera uma tela
- **THEN** a execução do CI traz as capturas dessa tela em cada estado e a diferença em relação à `main`

#### Scenario: Captura de referência atualizada
- **WHEN** uma mudança visual pedida pela tarefa recebe nota 10 do `QA` e o PR é mesclado
- **THEN** as capturas da tarefa passam a ser a nova referência da `main`

### Requirement: Artefatos para teste manual
O CI SHALL gerar artefatos instaláveis de teste (APK de debug para Android; build de simulador para iOS; build da web) e SHALL deixá-los acessíveis na execução, sem publicar em lojas.

#### Scenario: Usuário quer testar o app
- **WHEN** uma tarefa mobile chega a `estado:pr-aberto`
- **THEN** o PR inclui o link para os artefatos de teste da execução do CI

### Requirement: CI sem segredos de produção
O CI de branches de tarefa MUST NOT ter acesso a segredos de produção nem publicar em lojas, servidores ou sites.

#### Scenario: Workflow de tarefa tenta publicar
- **WHEN** um workflow disparado por branch de tarefa tenta acessar um environment de produção
- **THEN** o acesso é negado pela proteção do environment, restrito à `main`
