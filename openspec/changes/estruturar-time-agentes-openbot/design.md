# Design

## Context

Motivação em `proposal.md`; comportamento exigido nas specs desta change.

Estado atual (retrato de 26/11/2026, documentado no repositório privado de operação `Openbot`):

- **OpenBot 0.79.0** (`nightly-labs/openbot`) em Docker na VPS, sem portas publicadas, com isolamento de rede (`openbot-run-firewall.service`). A VPS tem **6 vCPUs e 17 GiB de RAM** (medido em 28/11; cerca de 12 GiB disponíveis) e hospeda outros projetos; o container do OpenBot está limitado no `compose.yaml` a 3 CPUs, 6 GiB (sem swap extra) e 4096 processos.
- Fluxos do OpenBot são grafos com nós `trigger`, `agent`, `condition` e `output`. Cada nó `agent` recebe uma tarefa em texto e devolve campos estruturados (`answer`), usados nas condições e nas mensagens (`{{campo}}`).
- Gatilhos e concorrência, lidos no código-fonte da v0.79.0 (`src/backend/workflows/workflows.ts` e `github-matching.ts`) e **testados na VPS em 28/11** com o repositório descartável `marciocobo/openbot-teste-gatilhos` (resultados em `docs/plataforma.md`):
  - Eventos de GitHub disponíveis: `issue.opened`, `issue.labeled`, `issue.closed`, comentários, `pr.opened`, `pr.updated`, `pr.merged`, `pr.reviewSubmitted`, `pr.checksFailed`, entre outros.
  - Gatilho de GitHub: o mesmo fluxo roda **em paralelo para issues/PRs diferentes**; um evento da mesma issue com execução aberta fica em espera e roda depois (confirmado na VPS). O payload traz `actor` (quem agiu), `author` e o rótulo adicionado.
  - Eventos causados pelo app do OpenBot (`openbotgit[bot]`) têm duas travas: o fluxo ignora o evento da própria saída no mesmo objeto por 1 hora (`self`), e numa mesma issue a quarta execução disparada pelo bot em 10 minutos, somando todos os fluxos, é descartada sem aviso (`chain`).
  - Com o servidor desconectado ou o fluxo pausado, os eventos do período não são entregues depois (lacuna `offline` no histórico).
  - Gatilhos de Telegram, Discord, Slack e webhook: uma execução aberta por fluxo; mensagens novas são ignoradas (origem da regra "um pedido por vez" do fluxo do `hub`).
  - Agentes: "Parallel threads per agent" (padrão 4) e "Threads at the same time" (limite do servidor); provedores que só rodam uma tarefa por vez ficam em sequência.
- Agentes Claude só funcionam em **Acesso completo** (o modo "Espaço de trabalho" falha no container por causa do `bwrap`). Todos os agentes usam o mesmo usuário do container e compartilham a conexão do GitHub. A conta conectada é a `dev-agentes` (sem administração), e os agentes só gravam em repositórios liberados no app `OpenBotGit`: ali, o `git` grava como `dev-agentes`, enquanto as ações pelo MCP e as saídas dos fluxos aparecem como `openbotgit[bot]`. O app tem **escrita em administração** nos repositórios liberados.
- O container tem `git`, `curl` e `python3`, mas **não tem** `gh`, `jq`, JDK, Android SDK, Node, Xcode nem macOS. iOS não compila em Linux.
- Fluxos ativos: `1. Telegram → Dev → QA → PR` e `2. Merge na main → QA → rollback`, ligados ao `marciocobo/hub`, que publica no site a cada merge.

## Goals / Non-Goals

**Goals:**
- Time de oito agentes configurado no OpenBot, com instruções versionadas neste repositório.
- Fluxos que levam uma issue `spec` até PRs prontos para merge, com aprovação do plano pelo usuário.
- Fila única que atende vários projetos, com até 2 tarefas em paralelo (limite configurável).
- Modelo de repositório de projeto (rótulos, modelos de issue, CI) aplicável a projetos novos e existentes.

**Non-Goals:**
- Publicar em Google Play, App Store, servidores ou sites (continua manual ou em fluxo à parte).
- Trocar a plataforma OpenBot ou a VPS, ou mudar o isolamento do container.
- Escrever o código de algum produto específico: o piloto só valida o time.
- Paralelismo acima do limite configurado, ou distribuído em várias VPS.
- Usar outro banco de dados além do PostgreSQL.
- Resolver as pendências de segurança já listadas no repositório `Openbot` (acesso à VPS e credenciais antigas), exceto onde elas bloqueiam este trabalho.

## Decisions

### D1. O GitHub é a fonte de verdade do estado
Especificação, plano, tarefas, estado (rótulos `estado:*`), dependências e histórico ficam nas issues e PRs. Os fluxos do OpenBot não guardam estado entre execuções; cada execução lê a issue, age e grava o resultado nela.
- *Por quê*: o OpenBot não tem armazenamento compartilhado confiável entre fluxos; o GitHub já é auditável, visível para o usuário e acessível a todos os agentes.
- *Alternativas*: banco no container (some se o volume for recriado, invisível ao usuário); planilha ou Notion (mais uma integração e mais um segredo).

### D2. Fluxos separados por fase, não um fluxo gigante
| Fluxo | Gatilho | Faz |
|---|---|---|
| `A. Spec → Plano` | issue com rótulo `spec` | triagem, consulta `Arquiteto`/`UX`, comenta o plano, `estado:aguardando-aprovacao` |
| `B. Plano aprovado → Tarefas` | rótulo `plano-aprovado` | cria as issues filhas com tipo, área, dependências e critérios de aceite; põe na fila |
| `C. Entrega` | rótulo `estado:em-andamento` em uma tarefa | especialista ⇄ `QA` (ciclos com nota até três 10 seguidos no mesmo commit, ver D12) → revisão do `Arquiteto` quando aplicável → PR |
| `D. Despachante` | tarefa mudou para `pr-aberto`, `bloqueado` ou `concluido`, plano aprovado, issue `bug`/`fix` aberta, ou varredura agendada a cada 15 minutos | libera dependências e, se houver vaga livre (abaixo do `limite_paralelo`), escolhe a próxima da fila e a marca `estado:em-andamento` |
| `E. Merge → QA pós-merge` | `pr.merged` na `main` | generaliza o Fluxo 2 atual para todos os projetos cadastrados |
| `F. Conectar repositório` | issue `conectar-repo` neste repositório | diagnóstico, PR de cadastro, spec de adaptação e ativação (D13) |
- *Por quê*: execuções curtas por fase reduzem o risco de travar e são fáceis de testar.
- *Alternativa*: um fluxo único com todas as fases (execução longa, difícil de retomar depois de uma falha).

### D3. Execução paralela com limite (padrão 2)
Decisão do usuário: até 2 tarefas em andamento ao mesmo tempo em todo o time, com o limite configurável. A fila é o conjunto de issues `estado:na-fila` de todos os projetos cadastrados; o `Despachante` marca uma nova tarefa como `estado:em-andamento` enquanto houver menos tarefas nesse estado do que o limite. A vaga é liberada quando a tarefa abre o PR (o merge do usuário não segura a fila), bloqueia ou conclui.
- **Como o OpenBot executa**: o fluxo `C` é disparado pelo rótulo `estado:em-andamento` e o OpenBot roda uma execução por issue em paralelo (confirmado na VPS, tarefa 1.2). Não há pistas nem fluxos clonados; o OpenBot só limita o total pelo "Turns at the same time" do servidor (8), então o limite de tarefas fica só no `Despachante`.
- **Cadeia de eventos do bot**: rótulos e comentários feitos pelos fluxos e pelos agentes saem como `openbotgit[bot]` e contam na trava `chain` (3 execuções por issue em 10 minutos). Regras: os ciclos especialista ⇄ `QA` ficam inteiros dentro de uma execução do fluxo `C`, registrados por comentário, sem trocar rótulo a cada ciclo; numa mesma issue, no máximo 2 trocas de estado feitas pelo bot em 10 minutos; o fluxo `D` age sobre a issue da próxima tarefa, não sobre a que disparou o evento.
- **Varredura**: o fluxo `D` também roda por agendamento a cada 15 minutos (gatilho `schedule`). Ele recupera tarefas paradas por evento descartado (`chain`) ou perdido (`offline`): tarefa `estado:em-andamento` sem execução aberta do fluxo `C` e sem atividade há mais de 15 minutos é retomada uma vez; se parar de novo, vai para `estado:bloqueado` com aviso.
- **Onde fica o limite**: no `registro.yaml` deste repositório (`limite_paralelo: 2`), lido pelo `Despachante` a cada despacho. Para mudar, um PR neste repositório.
- **Contagem segura**: o fluxo `D` também roda em paralelo para issues diferentes. Antes de iniciar uma tarefa, o `Despachante` reconta as tarefas `estado:em-andamento` de todos os projetos; se o total passar do limite, devolve a mais recente para `estado:na-fila`.
- **Evitar trabalho cruzado**: o `Orquestrador` cria dependência entre tarefas do mesmo plano que mexem nos mesmos módulos (spec `fila-execucao`), e conflitos com a `main` voltam como `prioridade:alta`.
- *Por quê 2*: dobra a capacidade (de cerca de 10 para cerca de 20 tarefas por dia no exemplo de 6 pessoas), cabe nos limites atuais do container (3 CPUs, 6 GiB), porque modelo e builds pesados rodam fora da VPS, e mantém poucos PRs abertos ao mesmo tempo.
- *Subir o limite*: só depois de medir CPU, memória e conflitos no piloto (tarefa 7.5); com 3 ou mais, avaliar aumentar o container no `compose.yaml` com confirmação do usuário.
- *Alternativas*: sequencial (versão anterior do plano: mais simples, metade da capacidade); pistas com fluxos clonados (desnecessárias, já que o OpenBot roda por issue).

### D4. Um agente por papel, com duas conversas simultâneas
Cada papel tem um único agente no OpenBot. Como duas tarefas podem cair no mesmo especialista (duas tarefas de `Web`, por exemplo) e o `QA` atende as duas, cada agente fica com "Parallel threads" igual ou maior que o limite de paralelismo (2), e "Threads at the same time" do servidor fica com folga para o `Orquestrador`, o `Arquiteto` e o QA pós-merge (sugestão: 8). Se o provedor Claude do OpenBot rodar só uma tarefa por vez, o segundo trabalho do mesmo agente espera: o paralelismo continua valendo entre agentes diferentes.

### D5. Isolamento por pasta e branch
Cada tarefa trabalha em `/data/work/<owner>-<repo>/issue-<n>/` (clone próprio, criado da `main` atualizada no início da tarefa) e na branch `agente/<n>-<resumo>`. A pasta é apagada quando a tarefa termina. Com duas tarefas ao mesmo tempo, isso impede que uma altere os arquivos da outra; é uma regra das instruções dos agentes, não uma barreira técnica, porque todos usam o mesmo usuário no container.

### D6. Build e testes no GitHub Actions
O CI do projeto é a fonte de verdade de build e testes:
- `android`, `web`, `backend` e módulo compartilhado KMP: `ubuntu-latest`.
- `ios`: `macos-latest` com Xcode, testes no simulador.
- Artefatos de teste (APK debug, `.app` do simulador, build da web) anexados à execução.
**Cobertura unitária ≥ 90%** (decisão do usuário), por módulo afetado, em cobertura de linhas, contando só testes unitários:
- `shared`, `androidApp` e backend Kotlin: Kover (`koverVerify` com `minBound(90)`), testes JVM/`commonTest`.
- `iosApp` (Swift): `xcodebuild test -enableCodeCoverage YES` + `xccov`, com script que falha abaixo de 90%.
- `web` e backend Node: Vitest (ou Jest) com `coverage.thresholds.lines: 90`.
- Testes de integração (PostgreSQL), UI e E2E rodam em jobs separados e não entram no percentual.
- Exclusões só em arquivo de configuração do projeto (código gerado, previews, `main`/`App` sem lógica), revisadas pelo `Arquiteto`.
- Em projetos já existentes abaixo de 90% (por exemplo, o `hub`), o mínimo vale para os módulos tocados pela tarefa; a primeira tarefa no projeto é subir a cobertura desses módulos, criada pelo `Orquestrador` no plano.

Os agentes usam o GitHub pelo servidor MCP que o OpenBot fornece (comentar, rótulos, issues, PRs). O que o MCP não cobre, como o status do CI (`check-runs` e `status` do commit) e apagar comentário, é feito com `curl` na API, com o acesso obtido pelo `git credential fill` do OpenBot, sem exibir nem gravar o token (verificado na tarefa 1.3). Dentro do container os agentes rodam o que for possível (testes Kotlin/JVM se o JDK for instalado na pasta `/data/tools`, lint, testes Python e Node se instalados), mas a aprovação depende do CI.
- *Por quê*: iOS exige macOS; instalar SDKs pesados no container consome a memória limitada e muda o isolamento.
- *Alternativas*: Mac próprio como runner (custo zero de minutos, mas exige máquina ligada e expõe o Mac); Xcode Cloud (só iOS, mais um sistema).

### D7. Stack de referência (padrão; o `Arquiteto` muda por ADR)
- **Mobile**: Kotlin Multiplatform; `shared` com domínio, dados e rede (Ktor, SQLDelight ou Room KMP, Koin, kotlinx.serialization, Coroutines/Flow); UI em Compose Multiplatform; SwiftUI apenas onde a experiência nativa do iOS exigir.
- **Arquitetura do app**: Clean Architecture em camadas (presentation, domain, data), MVI/UDF, modularização por feature, offline-first.
- **Web**: Next.js + TypeScript.
- **Backend/Dados**: API (Ktor ou Node, decisão por projeto em ADR) com contrato OpenAPI como fonte de verdade entre apps e backend.
- **Banco de dados: PostgreSQL** (decisão do usuário, fixa para todos os projetos). Migrações versionadas (Flyway no Ktor ou a ferramenta equivalente da stack escolhida), seeds só com dados fictícios, convenções de nomes em `snake_case`, chaves `uuid`, `created_at`/`updated_at` em `timestamptz`. No CI, PostgreSQL como *service container* na mesma versão de produção. Banco local nos apps (SQLDelight/Room no KMP) é cache offline, não substitui o PostgreSQL.
- *Por quê*: decisão do usuário (KMP e PostgreSQL); o OpenAPI deixa claro para `Android`, `iOS` e `Web` o que consumir do `Backend/Dados`.

### D8. Agentes e modelos
| Agente | Modelo | Papel |
|---|---|---|
| `Orquestrador` | `claude-opus-5-5` | Triagem, plano, quebra em tarefas, despacho e resumo |
| `Arquiteto` | `claude-opus-5-5` | ADRs, contratos (OpenAPI, módulos), revisão técnica |
| `UX` | `claude-sonnet-5-5` | Fluxos, especificação de telas, estados, acessibilidade e textos |
| `Android` | `claude-sonnet-5-5` | `androidApp` e partes Android do `shared` |
| `iOS` | `claude-sonnet-5-5` | `iosApp`, integração Swift e partes iOS do `shared` |
| `Web` | `claude-sonnet-5-5` | App web |
| `Backend/Dados` | `claude-sonnet-5-5` | API, modelo de dados, migrações, seeds fictícios |
| `QA` | `claude-sonnet-5-5` | Testes, leitura do CI, aprovação, QA pós-merge |
- Os agentes atuais `Dev` e `QA` são mantidos para os fluxos do `hub` até a migração (D10); o novo `QA` nasce das instruções do atual, ampliadas.
- *Alternativa*: `haiku` no `Orquestrador` para custo (pior qualidade de plano; pode ser usado só no `Despachante`, que é mecânico).

### D9. Formato da especificação e dos rótulos
- Modelo de issue `spec.yml`: objetivo, usuários, plataformas, critérios de aceite, fora de escopo, referências. Modelos `bug.yml` e `fix.yml`.
- Rótulos: `spec`, `plano-aprovado`, `bug`, `fix`, `feature`, `area:{ux,android,ios,web,backend,arquitetura}`, `conectar-repo`, `adaptacao` (spec de adaptação; neste repositório, `adaptacao-concluida` no pedido), `projeto-ativo` (libera a spec que esperava a adaptação), `estado:{triagem,aguardando-usuario,aguardando-aprovacao,na-fila,aguardando-dependencia,em-andamento,qa,pr-aberto,bloqueado,concluido}`, `prioridade:{alta,normal}`.
- Dependências: lista `Depende de: #12, #13` no corpo da issue filha (lida pelo `Despachante`).

### D10. Organização deste repositório
```
agentes/<papel>.md          instruções de cada agente (fonte de verdade; copiadas para o OpenBot)
fluxos/*.openbot-workflow.json  fluxos exportados (sem IDs de conexão)
modelos/repo-projeto/       .github/ISSUE_TEMPLATE, labels.json, workflows de CI, AGENTS.md
projetos/registro.yaml      registro de projetos (spec registro-projetos)
docs/                       operação, como abrir uma spec, limites, solução de problemas
```
O `Orquestrador` lê `projetos/registro.yaml` clonando este repositório (privado) com a conta `dev-agentes`, que recebe push sem administração para propor cadastros por PR; a `main` deste repositório fica protegida como a dos projetos.

### D11. Migração
1. Validar a plataforma (tarefas do grupo 1) e ajustar D2 a D4 conforme o resultado.
2. Montar tudo e testar num repositório piloto **sem publicação** (`marciocobo/openbot-piloto`, projeto KMP + web mínimo).
3. Manter os fluxos 1 e 2 do `hub` ativos durante o piloto, sem mexer neles.
4. Cadastrar o `hub` (marcado "publica em produção") e pausar os fluxos 1 e 2 depois de um ciclo completo bem-sucedido.
- *Rollback*: pausar os fluxos novos e retomar os fluxos 1 e 2; issues e branches criados ficam no GitHub para análise.

### D13. Conexão de repositório: diagnóstico → cadastro → adaptação → ativo
Fluxo `F. Conectar repositório`, disparado por issue `conectar-repo` **neste** repositório (o registro mora aqui):
1. **Diagnóstico** (somente leitura, `Orquestrador` + `Arquiteto`), comentado item a item como `ok`/`falta`/`não se aplica`:

| Item | Como verificar |
|---|---|
| Acesso | clone e push numa branch `agente/diagnostico` apagada em seguida |
| Proteção da `main` | regras da `main` lidas pela API (`rules/branches/main`): PR obrigatório, sem push forçado, sem exceção para os agentes; nunca um push de teste na `main` |
| Stack e plataformas | arquivos do projeto (`build.gradle.kts`, `Package.swift`, `package.json`, `pyproject.toml`...) |
| CI | workflows presentes e última execução da `main` verde |
| Cobertura unitária | relatório do CI ou execução local dos testes no clone; percentual por módulo |
| Capturas de tela | testes de captura e referências versionadas |
| Banco | PostgreSQL ou outro (outro banco = `falta`, decisão do usuário) |
| Modelos e rótulos | `.github/ISSUE_TEMPLATE` e rótulos de D9 |
| Publicação | workflows disparados por push na `main` que fazem deploy |
2. **Cadastro**: PR neste repositório adicionando o item ao `registro.yaml` com `situacao: em-adaptacao` (ou `ativo`, se nada faltar). O merge é do usuário.
3. **Adaptação**: o `Orquestrador` abre no repositório do projeto uma issue `spec` (rótulo `adaptacao`) de adaptação, já com o Plano v1 comentado, com uma tarefa por `falta` (aplicar rótulos e modelos, criar CI do padrão, capturas de referência, subir cobertura por módulo, proteger publicação). Ela segue o fluxo normal: plano aprovado, fila, QA com nota 10.
4. **Ativação**: ao concluir a spec de adaptação, o fluxo `E` põe `adaptacao-concluida` no pedido, que dispara o novo diagnóstico; sem `falta`, PR mudando `situacao` para `ativo`.
- Durante a adaptação, specs comuns, bugs normais e fixes esperam em `estado:aguardando-dependencia`; só a spec de adaptação e bugs `prioridade:alta` andam. Na ativação, specs recebem `projeto-ativo` (o fluxo `A` planeja) e bugs e fixes voltam à fila.
- Itens que só o usuário resolve (proteger a `main`, conceder acesso, trocar o banco) não viram tarefa de agente: o pedido fica em `estado:aguardando-usuario` com a instrução.
- *Por quê*: qualquer repositório pode entrar, mas só recebe trabalho normal quando o QA consegue dar nota 10 (CI, cobertura, capturas).
- *Alternativa*: cadastro manual editando o `registro.yaml` (continua possível, mas o diagnóstico roda do mesmo jeito na primeira spec do projeto).

### D14. Pessoas e permissões
Papéis, no `registro.yaml`, por conta do GitHub:

| Papel | Pode |
|---|---|
| Dono do time | tudo; conecta repositórios, altera o registro, único que faz merge em projetos que publicam em produção |
| `responsaveis` (por projeto) | abrir pedidos, aprovar plano (`plano-aprovado`), confirmar `prioridade:alta`, fazer merge, `/assumir` pedidos de terceiros |
| `solicitantes` (por projeto) | abrir `spec`, `bug` e `fix`, comentar e responder perguntas do `Orquestrador` |

- **Verificação**: todo fluxo que reage a issue, rótulo ou comentário começa com uma etapa do `Orquestrador` (modelo `haiku` basta) que lê o autor do evento no payload (`data.actor`, confirmado na tarefa 1.1) e o compara com o registro. Fora da lista: comenta, desfaz o rótulo quando for o caso e para. Eventos de `openbotgit[bot]` são do próprio time: valem para rótulos `estado:*`, mas **nunca** para `plano-aprovado` e `prioridade:alta`, que só valem quando o `actor` é um responsável.
- **Permissão do app**: o `OpenBotGit` tem escrita em administração nos repositórios liberados, e as ações dos agentes saem por ele. A proteção da `main` vale só se o app não estiver na lista de *bypass* dos rulesets; o diagnóstico do fluxo `F` confere isso e a lista de repositórios liberados no app, que deve conter só os cadastrados.
- **Repositórios públicos**: no plano gratuito do GitHub, repositório privado não aceita ruleset nem proteção de branch (verificado em 28/11 neste repositório). Decisão do usuário: este repositório, o piloto e os projetos atendidos ficam **públicos**, sem dados de infraestrutura nem segredos. Um projeto privado só entra se a conta dona tiver plano que permita proteger a `main`; senão o diagnóstico marca a proteção como `falta`.
- **Merge automático em projeto sem produção** (decisão do dono do time em 29/11/2026): com `publica_em_producao: false`, o `Orquestrador` mescla por squash o PR de tarefa aprovado com três 10 e o PR de rollback aprovado, depois de conferir o `CI concluído`; o ruleset desses projetos exige 0 aprovações, não restringe atualizações da `main` (sem a regra `update`, que só deixa o administrador mesclar) e mantém PR obrigatório, CI, só squash, sem push forçado e sem apagar. Merge recusado (conflito, CI, proteção) não é contornado: pede revisão, e a varredura de 15 minutos tenta de novo no máximo uma vez por hora. O plano continua aprovado por um responsável. Em projeto que publica, nada muda: revisão pedida e merge do dono do time. Risco aceito: no projeto sem produção, a `dev-agentes` e o app também conseguem mesclar PRs sem revisão; a proteção que sobra é o CI exigido e o QA.
- **Merge**: garantido pelo GitHub, não pelo agente. Em projeto que publica, ruleset da `main` com PR obrigatório e restrição de atualização aos responsáveis (no `hub`, só ao dono do time). Em projeto sem produção, PR obrigatório, CI exigido e sem a restrição de atualização, para o merge automático do `Orquestrador`. Solicitantes ficam com permissão de *triage* (abrem issues e comentam, sem merge). O diagnóstico do fluxo `F` confere isso.
- **Rótulos**: a permissão *triage* deixa solicitantes adicionarem rótulos; por isso `plano-aprovado` e `prioridade:alta` são conferidos pelo autor do evento, e não pela simples presença do rótulo.
- **Avisos**: menção `@conta` na issue ou no PR, que o GitHub entrega por e-mail e no app de cada pessoa. Como cada menção vira e-mail e inscreve a pessoa na issue, o time só menciona quem precisa agir (plano para aprovar, bloqueio, pergunta, prioridade a confirmar, CI para reexecutar, decisão depois de rollback); PR de tarefa ou de rollback pronto para merge recebe pedido de revisão aos responsáveis, que aparece em "Review requested" e no e-mail com o motivo `review_requested`. Recebimento, despacho, entrega, ciclos de QA, conclusão e resumo final saem sem `@` (decisão do dono do time em 29/11/2026). Do lado de cada pessoa, o repositório em "Participating and @mentions" e um filtro de e-mail pelos motivos `mention` e `review_requested` deixam na caixa de entrada só essas etapas. O Telegram continua só com o dono do time. Lembrete diário, no comentário de resumo da spec, dos PRs esperando merge há mais de 4 horas.
- **Justiça na fila**: rodízio entre projetos na mesma prioridade e no máximo metade das vagas por projeto quando outro projeto tem tarefa pronta (spec `fila-execucao`). Com limite 2, cada projeto ocupa uma vaga enquanto houver disputa.
- *Alternativas*: times do GitHub (`@org/time`) em vez de listas no registro (mais simples para organizações, mas os repositórios de hoje são pessoais); aprovação por comentário `/aprovar` em vez de rótulo (mais fácil de auditar o autor, mas menos visível na lista de issues; pode ser somado depois).

### D12. Ciclo de validação do QA com nota 0–10
Decisão do usuário: cada ciclo de QA tem quatro verificações e termina numa nota; só três ciclos seguidos com nota 10 sobre o mesmo commit seguem para o PR.

| Verificação | Como | Evidência |
|---|---|---|
| Comparação com a spec | cada critério de aceite da tarefa e da spec de origem marcado como atendido ou não | tabela critério → resultado → evidência |
| Testes visuais | capturas de tela do CI comparadas com a especificação de telas do `UX` e com a referência da `main` | capturas e diferenças anexadas |
| Regressivo | suíte completa do projeto + fluxos principais das plataformas afetadas | execução do CI e lista de fluxos |
| CI e cobertura | build verde em todas as plataformas afetadas e cobertura unitária ≥ 90% | link da execução e percentuais |

- **Capturas de tela** (sem emulador no container): Android com Roborazzi (Compose, roda na JVM do Ubuntu), iOS com `swift-snapshot-testing` no runner macOS, web com Playwright. As referências da `main` ficam versionadas no repositório do projeto; a tarefa que muda uma tela de propósito atualiza a referência e o `QA` confere a mudança.
- O `QA` vê as imagens pelo modelo (o Claude lê imagens) para comparar com a especificação do `UX`; a diferença de pixels do CI aponta onde olhar.
- **Nota**: inteira, de 0 a 10. 10 = nenhum problema em nenhuma verificação. Qualquer problema, mesmo cosmético, tira a nota de 10, e o relatório lista cada um com o esperado, o obtido e os passos. Regra indicativa para a nota abaixo de 10 (só para mostrar a distância até o fim; a decisão é sempre "10 ou volta"): critério de aceite não atendido ou regressão funcional ≤ 5; CI vermelho ou cobertura < 90% ≤ 6; só problemas visuais ou de texto 7–9.
- **Três 10 seguidos** (decisão do usuário, 29/11/2026): depois do primeiro 10, o `QA` repete o ciclo completo (as quatro verificações) sobre o mesmo commit até somar três 10 seguidos. Qualquer nota menor zera a contagem e a tarefa volta ao especialista; um commit novo também recomeça a contagem. Custo: cerca de três vezes o tempo de QA por tarefa aprovada.
- **Sem limite fixo de ciclos**, como pedido. Proteção: três ciclos seguidos sem a nota subir → `bloqueado` e aviso ao usuário com o histórico (spec `ciclo-entrega-tarefas`). O tempo limite de cada etapa continua valendo.
- O histórico de ciclos (nota, commit, relatório) é comentado na issue da tarefa e resumido no PR.
- O QA pós-merge (fluxo `E`) usa o mesmo ciclo, a mesma nota e os mesmos três 10 seguidos sobre a **ponta atual da `main` que contém o merge** (o commit de merge sozinho pode ter o CI cancelado por um merge seguinte ou mudanças já revertidas, e o app não reexecuta CI). A repetição pedida por comentário de um responsável numa tarefa bloqueada também valida a ponta atual.
- *Alternativas*: aprovar com nota ≥ 8 (mais rápido, mas deixa problemas conhecidos entrarem na `main`; contrária à decisão do usuário); limite fixo de três voltas (versão anterior do plano; trocada pela proteção de nota estagnada).

## Risks / Trade-offs

- [Os gatilhos de issue não se comportarem como esperado na VPS] → testado em 1.1 e 1.2: os gatilhos funcionam, plano A mantido. O plano B (mensagem no Telegram com o link da issue) fica descartado.
- [Eventos do bot descartados pela trava `chain` ou perdidos com o servidor offline, deixando a tarefa parada sem aviso] → regras de D3 (ciclos dentro do fluxo `C`, no máximo 2 trocas de estado do bot por issue em 10 minutos) e varredura do `Despachante` a cada 15 minutos; medir no piloto quantas retomadas a varredura faz.
- [Repositórios públicos expõem o código, o plano e as issues] → nada de segredos, IPs, nomes de outros projetos da VPS ou dados reais nos repositórios e nas issues; regra nas instruções comuns dos agentes e no modelo de issue; segredos só em environments do GitHub.
- [App `OpenBotGit` com escrita em administração: um agente pode alterar proteções e configurações dos repositórios liberados] → rulesets sem *bypass* para o app, conferidos pelo fluxo `F`; regras comuns dos agentes proíbem mexer em configurações; app liberado só nos repositórios cadastrados.
- [Dois gatilhos quase simultâneos fazem o `Despachante` iniciar duas tarefas] → o fluxo `D` roda em paralelo para issues diferentes, então o risco é real: antes de marcar uma tarefa, o `Despachante` consulta de novo se há issue `estado:em-andamento` em todos os projetos e, se houver duas, devolve a mais nova para `estado:na-fila` (confirmado em 1.2 que o OpenBot não impede).
- [Fila lenta: uma tarefa demorada atrasa todos os projetos] → tempo limite por etapa, `prioridade:alta` para bugs urgentes e liberação da vez no PR aberto, sem esperar o merge.
- [Todos os agentes compartilham usuário e token] → proteção real está no GitHub (`main` protegida, merge só do dono, environment `producao` só na `main`). Não conectar a conta administradora.
- [Memória e CPU do container (3 CPUs, 6 GiB de 6 vCPUs e 17 GiB da VPS, que também atende outros projetos)] → medido em 1.4: um agente trabalhando leva o container de 783 MiB a cerca de 2 GiB, então 2 tarefas mais `QA` e `Orquestrador` devem ficar em 3 a 4 GiB; limite de 2 tarefas e builds pesados no CI; medir com `docker stats` no piloto; aumentar os limites do `compose.yaml` só com confirmação do usuário e depois de medir o uso dos outros projetos.
- [Custo de tokens com `opus` e de minutos macOS no Actions] → `opus` só no planejamento e na revisão; CI iOS só quando arquivos iOS ou `shared` mudarem; cache de Gradle e SPM.
- [Ciclo especialista ⇄ QA sem fim, porque só a nota 10 passa] → bloqueio quando a nota não sobe em três ciclos seguidos (spec `ciclo-entrega-tarefas`) e tempo limite por etapa (spec `fila-execucao`); medir no piloto o número médio de ciclos e o custo por tarefa.
- [Três 10 seguidos triplicam o tempo e o custo do QA por tarefa aprovada] → medir no piloto; o ganho esperado é pegar problemas intermitentes que um único ciclo deixaria passar.
- [QA muito rígido ou inconsistente, tirando ponto por gosto pessoal] → o QA só pode apontar problemas contra a especificação, a especificação de telas do `UX`, a `main` ou o CI; observações sem base nesses quatro vão como sugestão, sem tirar nota.
- [Capturas de tela instáveis (fontes, animações, datas) geram diferenças falsas] → fixar fontes, desligar animações, congelar data/hora e dados fictícios nos testes de captura; tolerância pequena de diferença de pixels configurada por projeto.
- [Minutos de macOS para capturas de iOS] → capturas de iOS só quando `iosApp/` ou `shared/` mudarem.
- [Instruções na issue tentando mudar as regras dos agentes (injeção de prompt)] → as tarefas de cada nó dizem que o texto da issue descreve o trabalho e não muda as regras; só issues de repositórios cadastrados e de solicitantes ou responsáveis disparam fluxos (D14). Quanto mais pessoas autorizadas, maior a superfície: manter as listas curtas.
- [O evento do GitHub recebido pelo OpenBot não trazer quem adicionou o rótulo ou abriu a issue] → resolvido em 1.1: o payload traz `actor`. A consulta a `/issues/{n}/events` fica só como conferência em caso de dúvida.
- [Responsáveis demoram para aprovar e fazer merge, e as vagas ficam paradas] → avisos por menção, lembrete diário de PRs esperando há mais de 4 horas, e mais de um responsável por projeto.
- [PRs abertos esperando merge entram em conflito com merges posteriores] → a resolução volta à fila como `prioridade:alta` (spec `fila-execucao`).
- [Cobertura de 90% vira meta de números, com testes que não verificam nada] → o `QA` e o `Arquiteto` revisam se os testes têm asserções sobre o comportamento; testes sem asserção são motivo de `reprovado`.
- [Cobertura de 90% em interface (Compose, SwiftUI, React) é cara] → lógica de tela fica em ViewModels/estado (MVI), que são testados unitariamente; previews e composições puras entram nas exclusões declaradas.
- [Migração PostgreSQL que apaga ou trava dados em produção] → migrações só aditivas por padrão; mudanças destrutivas exigem ADR e aprovação na issue; aplicação em produção fica fora dos agentes.

## Open Questions

- Nome final do repositório piloto (padrão: `marciocobo/openbot-piloto`).
- Se o `Despachante` deve usar `haiku` para economizar, depois de medir a qualidade no piloto.
- Versão do PostgreSQL de referência (padrão: a última estável suportada pelo provedor escolhido em cada projeto).
