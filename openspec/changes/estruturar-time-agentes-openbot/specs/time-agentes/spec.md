# Spec Delta

## Purpose

Define os papéis do time de agentes no OpenBot, o que cada um pode e não pode fazer, e o formato com que entregam resultados uns aos outros.

## ADDED Requirements

### Requirement: Papéis do time
O sistema SHALL disponibilizar oito agentes com papéis distintos: `Orquestrador` (planejamento e coordenação), `Arquiteto` (arquitetura, ADRs e revisão técnica), `UX` (fluxos, telas e critérios de usabilidade), `Android`, `iOS`, `Web`, `Backend/Dados` (APIs, modelo de dados e migrações em PostgreSQL) e `QA` (testes e aprovação).

#### Scenario: Tarefa atribuída ao especialista da área
- **WHEN** uma tarefa tem área `ios`
- **THEN** ela é executada pelo agente `iOS` e por nenhum outro especialista de implementação

#### Scenario: Tarefa sem área conhecida
- **WHEN** uma tarefa não tem área ou tem uma área fora da lista
- **THEN** o `Orquestrador` não a inicia e pede a correção no plano

### Requirement: Especificação de telas comparável
O agente `UX` SHALL entregar, para cada tela, a descrição de layout, textos, cores, tamanhos e comportamento nos estados principal, vazio, carregando e erro, de forma que o `QA` possa comparar uma captura de tela com ela item a item.

#### Scenario: Tela sem estado de erro especificado
- **WHEN** a especificação de uma tela não descreve o estado de erro
- **THEN** o `QA` registra a falta no relatório e a tarefa volta ao `UX` antes da implementação seguir

### Requirement: Separação entre implementar e aprovar
O agente `QA` MUST NOT alterar o código de produção, e nenhum agente de implementação SHALL aprovar o próprio trabalho.

#### Scenario: QA encontra defeito
- **WHEN** o `QA` encontra um defeito em uma branch de tarefa
- **THEN** ele registra passos, esperado e obtido, e devolve ao especialista sem corrigir o código

### Requirement: Limites de Git e GitHub
Todos os agentes MUST alterar projetos somente por Git, em branch própria da tarefa, e MUST NOT fazer push na `main`, merge, aprovação de PR, ou alterar proteções, configurações, segredos, workflows de publicação ou arquivos de deploy sem autorização explícita do usuário na issue. A única exceção é o merge automático do `Orquestrador` em projetos sem produção, conforme a spec `pessoas-permissoes`.

#### Scenario: Tarefa pede mudança em arquivo de publicação
- **WHEN** uma tarefa exige alterar `.github/workflows` de publicação ou arquivos de deploy
- **THEN** o agente para, marca a tarefa como bloqueada e pede autorização na issue

#### Scenario: Tentativa de push na main
- **WHEN** um agente precisaria enviar commits diretamente para a `main`
- **THEN** ele não envia e entrega o trabalho pela branch da tarefa

### Requirement: Contrato de saída estruturado
Cada agente SHALL encerrar cada etapa com uma resposta estruturada contendo pelo menos: situação (`concluido`, `reprovado` ou `bloqueado`), repositório, branch, commit e resumo; o `QA` SHALL informar também a nota de 0 a 10 do ciclo, quantas notas 10 seguidas o commit já tem, o resultado da comparação com a especificação, dos testes visuais e dos regressivos, o que foi executado e o que ficou sem teste.

#### Scenario: Etapa sem commit
- **WHEN** um especialista termina sem produzir commit
- **THEN** a resposta informa branch e commit como `nenhum` e a situação como `bloqueado`, com o motivo no resumo

#### Scenario: QA sem execução de testes
- **WHEN** o `QA` não conseguiu executar os testes necessários
- **THEN** a situação é `bloqueado` e o relatório nunca afirma que algo foi testado sem ter sido executado

### Requirement: Credenciais e dados sensíveis
Nenhum agente SHALL pedir, exibir, gravar em repositório ou comentar em issues senhas, tokens, chaves ou valores de arquivos `.env`, nem acessar a VPS fora do próprio ambiente de trabalho.

#### Scenario: Tarefa precisa de segredo
- **WHEN** uma tarefa depende de uma chave de API para ser testada
- **THEN** o agente usa dados fictícios ou bloqueia a tarefa pedindo que o usuário configure o segredo no GitHub, sem pedir o valor
