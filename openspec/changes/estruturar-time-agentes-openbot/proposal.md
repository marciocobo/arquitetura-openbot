# Proposal

## Why

Hoje o OpenBot na VPS tem só dois agentes de trabalho (`Dev` e `QA`) e um fluxo que atende um pedido por vez, disparado pelo Telegram e amarrado ao repositório `marciocobo/hub`. Para desenvolver produtos mobile (Android e iOS), web e backend, é preciso um time completo de agentes especialistas, coordenado por um orquestrador, que receba uma especificação, planeje, distribua o trabalho e execute features, bugs e correções de vários projetos, com algumas tarefas em paralelo até um limite configurável, com o usuário aprovando só o plano e o merge.

## What Changes

- Novo **time de agentes** no OpenBot, cada um com papel, instruções, modelo e limites próprios: `Orquestrador`, `Arquiteto`, `UX`, `Android`, `iOS`, `Web`, `Backend/Dados` e `QA`.
- Nova **entrada por GitHub Issues**: o usuário abre uma issue de especificação (rótulo `spec`) no repositório do projeto; o Telegram passa a ser só canal de avisos.
- O `Orquestrador` **planeja** a especificação (com apoio do `Arquiteto` e do `UX`), publica o plano na issue e **espera a aprovação** do usuário antes de criar as tarefas.
- Cada tarefa vira uma **issue filha** (tipo `feature`, `bug` ou `fix`; área; dependências) e segue um **ciclo de entrega** padronizado: implementação pelo especialista → validação em CI → QA → PR → merge pelo usuário → QA pós-merge.
- **Execução paralela com limite, por fila única**: até 2 tarefas ao mesmo tempo (limite configurável), de qualquer projeto, ordenadas por prioridade, chegada e dependências, com clone e branch próprios por tarefa. Tarefas que mexem nos mesmos módulos ficam em sequência.
- **QA com nota de 0 a 10 por ciclo**: em cada ciclo, o `QA` faz testes visuais, comparação com a especificação e testes regressivos, e dá uma nota. Abaixo de 10 a tarefa volta ao time para correção e passa de novo pelo QA. O PR só é aberto depois de **três ciclos seguidos com nota 10 sobre o mesmo commit**; depois do merge, a `main` é aprovada da mesma forma.
- **Cobertura mínima de 90% nos testes unitários** de todo desenvolvimento de back e front (backend, Android, iOS, web e módulo compartilhado KMP), medida e exigida pelo CI e pelo QA.
- **Banco de dados PostgreSQL** em todos os backends, com migrações versionadas e testes em PostgreSQL descartável no CI.
- **Registro de projetos**: cada projeto (repositório, plataformas, stack, regras de publicação) é cadastrado uma vez e o time passa a atendê-lo.
- **Várias pessoas por projeto**: cada projeto tem `responsaveis` (aprovam plano, fazem merge e confirmam prioridade alta) e `solicitantes` (abrem specs, bugs e fixes). Issues de outras contas não disparam trabalho; projetos que publicam em produção só aceitam merge do dono do time; avisos vão por menção no GitHub para cada pessoa e pelo Telegram só para o dono do time; a fila faz rodízio entre projetos e evita que um projeto ocupe todas as vagas.
- **Conexão de qualquer repositório GitHub**: o usuário pede a conexão por uma issue `conectar-repo`; o `Orquestrador` diagnostica o repositório (acesso, proteção da `main`, stack, CI, cobertura, capturas, banco, publicação), propõe o cadastro por PR e cria uma especificação de adaptação com o que falta. O projeto só recebe especificações normais depois de adaptado.
- **Validação por CI no GitHub Actions** como fonte de verdade de build e testes (Linux para Android, web e backend; macOS para iOS), porque o container da VPS não compila iOS.
- Stack padrão para mobile: **Kotlin Multiplatform + Compose Multiplatform**, alterável por projeto via ADR do `Arquiteto`.
- Os fluxos atuais (`1. Telegram → Dev → QA → PR` e `2. Merge na main → QA → rollback`) continuam ativos até o novo time ser validado em um repositório piloto; depois são substituídos.

## Capabilities

### New Capabilities

- `pessoas-permissoes`: papéis de pessoas por projeto (dono do time, responsáveis, solicitantes), quem pode pedir trabalho, aprovar plano, fazer merge e definir prioridade, e como cada pessoa é avisada.
- `registro-projetos`: conexão de repositórios GitHub (pedido, diagnóstico, cadastro, adaptação e ativação), cadastro dos projetos atendidos (repositório, plataformas, stack, comandos de verificação, regras de publicação) e o que acontece com pedidos de projetos não cadastrados.
- `time-agentes`: papéis do time, responsabilidades, permissões, limites de segurança e o contrato de entrada e saída de cada agente.
- `orquestracao-especificacoes`: recebimento da especificação por issue, triagem, plano, aprovação do usuário, quebra em tarefas e acompanhamento do estado até a conclusão.
- `ciclo-entrega-tarefas`: caminho de cada tarefa (feature, bug, fix) da implementação ao QA pós-merge, incluindo devolução, bloqueio e rollback.
- `fila-execucao`: fila única entre todos os projetos com limite de tarefas em paralelo (padrão 2), prioridade, dependências, isolamento, conflitos e tempo limite.
- `validacao-ci`: validação de build e testes por plataforma no GitHub Actions (incluindo backend sobre PostgreSQL) e uso desse resultado pelo QA e pelo orquestrador.

### Modified Capabilities

_Nenhuma: o projeto ainda não tem especificações._

## Impact

- **OpenBot na VPS** (versão 0.79.0): novos agentes e novos fluxos; com até 2 tarefas ao mesmo tempo, o uso cabe nos limites atuais do container, a medir no piloto (o container está limitado a 3 CPUs e 6 GiB, numa VPS de 6 vCPUs e 36 GB que hospeda outros projetos); mais consumo de tokens dos modelos Claude.
- **GitHub**: novos rótulos, modelos de issue e workflows de CI em cada projeto; a conta `dev-agentes` precisa de push (sem administração) nos repositórios conectados e neste repositório, para propor cadastros por PR; só repositórios GitHub são aceitos; minutos de macOS no Actions têm custo maior em repositórios privados.
- **Este repositório** passa a guardar as instruções dos agentes, os fluxos exportados, os modelos para repositórios de projeto, o registro de projetos e a documentação de operação.
- **Fluxos atuais do `hub`**: mantidos durante o piloto; o `hub` publica no site a cada merge, então o piloto usa um repositório separado, sem publicação.
- Regras atuais continuam valendo: agentes só alteram por Git em branch própria, nunca fazem push na `main`, e a conta administradora do GitHub não é conectada ao OpenBot. Merge só por pessoas, exceto o merge automático do `Orquestrador` em projetos que não publicam em produção (tarefas e rollbacks aprovados pelo QA).
