# Fluxos do time no OpenBot

Grupo 6. Cada fluxo é versionado em [`fluxos/`](../fluxos/) e importado no OpenBot pela interface web (Fluxos de trabalho → Todos os fluxos → Importar). A cópia importada entra **pausada**: retome pelo mesmo menu. Para atualizar um fluxo, importe a versão nova, confira que não há avisos nas etapas, apague a antiga (o "Desfazer" fica alguns segundos na tela; não recarregue a página antes) e retome a nova.

## Como as etapas passam informação (lido no código da v0.79.0)

- Cada etapa de agente declara campos de resposta (`answer`). Uma etapa enxerga os campos da **etapa anterior mais próxima** que tem resposta, atravessando só condições e aprovações (`workflowAnswerSources`). Os campos do gatilho (`repository`, `number`, `actor`, `author`, `comment_body`...) chegam só à primeira etapa de agente.
- Por isso cada agente repassa o que as próximas etapas precisam (`va_repositorio`, `va_issue` → `tr_repositorio`, `tr_issue`).
- `{{campo}}` é preenchido também na tarefa do agente, não só nas mensagens de saída.
- Campo que só existe em alguns caminhos (por exemplo, o parecer do `Arquiteto` quando ele não é consultado) precisa ser opcional (`nome?: tipo`); senão o OpenBot avisa "Nenhuma etapa anterior fornece ..." e a etapa falha.
- Os nomes dos campos têm o prefixo da etapa (`va_`, `tr_`, `ar_`, `ux_`, `pl_`) para não colidir.

## A. Spec → Plano (tarefa 6.1)

Arquivo: [`fluxos/a-spec-plano.openbot-workflow.json`](../fluxos/a-spec-plano.openbot-workflow.json). Importado e ativo em 28/11/2026.

| Etapa | Agente | Faz |
|---|---|---|
| Gatilho 1 | — | Rótulo `spec` adicionado (inclui issue aberta pelo modelo), sem bot |
| Gatilho 2 | — | Comentário de pessoa numa issue `spec` (resposta à triagem ou pedido de ajuste do plano) |
| Verificar autor e projeto | `Agent-Orquestrador` | Registro, papel de quem pediu, estado atual; repositório fora do registro → `estado:bloqueado` |
| Triagem | `Agent-Orquestrador` | Objetivo, plataformas e critérios; faltando → `estado:aguardando-usuario`; completa → `estado:triagem`; decide se consulta `Arquiteto` e `UX` |
| Parecer do Arquiteto | `Agent-Arquiteto` | Só com mudança de arquitetura, dados, integração ou módulos; sem branch nem comentário |
| Parecer do UX | `Agent-UX` | Só com interface; sem branch nem comentário |
| Publicar o plano | `Agent-Orquestrador` | Comentário no formato do plano, mencionando os responsáveis; `estado:aguardando-aprovacao`; versão seguinte quando já há plano |

Repositórios vigiados: `marciocobo/openbot-piloto` e `marciocobo/openbot-teste-gatilhos` (este, fora do registro de propósito, para o caso "não cadastrado"). Ao cadastrar um projeto, inclua o repositório nos dois gatilhos.

### Verificação no piloto, 28/11/2026

| Caso | Issue | Resultado |
|---|---|---|
| Spec completa com mudança de tela | [piloto #2](https://github.com/marciocobo/openbot-piloto/issues/2) | Recebimento, **Plano v1** com 4 tarefas (UX → Android → iOS; web depois do UX), parecer do `UX`, `Arquiteto` "não se aplica"; `estado:aguardando-aprovacao` |
| Pedido de ajuste do plano (comentário) | piloto #2 | **Plano v2** com o que mudou no início (T3 de iOS juntada na T2). O agente não trocou o rótulo de novo porque a issue já tinha 2 trocas de estado em 10 minutos (regra de D3) e avisou isso no comentário |
| Spec incompleta (sem plataformas e critérios) | [piloto #3](https://github.com/marciocobo/openbot-piloto/issues/3) | Pergunta exatamente o que falta, com exemplos; `estado:aguardando-usuario`; sem plano |
| Resposta com o que faltava (comentário) | piloto #3 | Triagem completa e **Plano v1** com ADR do `Arquiteto` (navegação e `GET /itens/{id}`), parecer do `UX` e 6 tarefas; aponta o conflito de arquivos com a spec #2 |
| Repositório não cadastrado | [teste-gatilhos #4](https://github.com/marciocobo/openbot-teste-gatilhos/issues/4) | Explica que o projeto não está no registro e como pedir a conexão; `estado:bloqueado` |

As specs #2 e #3 ficam abertas, esperando `plano-aprovado`, para o teste do fluxo `B` (6.2).

## B. Plano aprovado → Tarefas (tarefa 6.2)

Arquivo: [`fluxos/b-plano-aprovado-tarefas.openbot-workflow.json`](../fluxos/b-plano-aprovado-tarefas.openbot-workflow.json). Importado e ativo em 28/11/2026.

| Etapa | Agente | Faz |
|---|---|---|
| Gatilho | — | Rótulo `plano-aprovado` adicionado, sem bot |
| Conferir a aprovação | `Agent-Orquestrador` | Projeto no registro, quem aprovou é responsável, a issue é `spec` em `estado:aguardando-aprovacao` com plano publicado; senão remove o rótulo e explica |
| Criar as tarefas | `Agent-Orquestrador` | Uma issue filha por tarefa do último plano, na ordem: `[T<n>]`, `Especificação: #`, `Plano:`, `Depende de:`, critérios de aceite; rótulos de tipo, área, prioridade e estado (`na-fila` ou `aguardando-dependencia`); não duplica em execução repetida; spec em `estado:em-andamento` com o resumo |

Mesmos repositórios vigiados do fluxo `A`.

### Verificação no piloto, 28/11/2026

- **Antes de `plano-aprovado`**: com os planos das specs #2 e #3 publicados, o piloto só tinha as duas specs e nenhuma branch `agente/*`. A spec #3, que não foi aprovada, continua sem tarefas.
- **Depois de `plano-aprovado` na #2** (pelo dono do time, responsável), a partir do plano v2:

| Issue | Tarefa | Rótulos | Depende de |
|---|---|---|---|
| [#4](https://github.com/marciocobo/openbot-piloto/issues/4) | [T1] Especificar a linha do total na tela Itens | `feature`, `area:ux`, `prioridade:normal`, `estado:na-fila` | — |
| [#5](https://github.com/marciocobo/openbot-piloto/issues/5) | [T2] Lógica do total no shared e linha na tela compartilhada | `feature`, `area:android`, `prioridade:normal`, `estado:aguardando-dependencia` | #4 |
| [#6](https://github.com/marciocobo/openbot-piloto/issues/6) | [T3] Linha do total na web | `feature`, `area:web`, `prioridade:normal`, `estado:aguardando-dependencia` | #4 |

  Cada filha traz os critérios de aceite numerados e o fora de escopo do plano; a spec #2 foi para `estado:em-andamento` com o comentário de resumo (tabela com estado, dependências, PR e nota do QA). Nenhuma branch foi criada: iniciar as tarefas é do `Despachante` (6.5).
- Fica para a 6.9.1: `plano-aprovado` adicionado por quem não é responsável (precisa das contas de teste).

## C. Entrega (tarefa 6.3)

Arquivo: [`fluxos/c-entrega.openbot-workflow.json`](../fluxos/c-entrega.openbot-workflow.json) (31 etapas). Importado em 28/11/2026; versão com os três 10 seguidos ativa desde 29/11/2026.

```
estado:em-andamento → Preparar (Orquestrador) → roteador por área (6 condições)
  → especialista da área (UX, Android, iOS, Web, Backend/Dados ou Arquiteto) → entregou?
  → Ciclo de QA (nota 0–10) → nota 10? → três 10 seguidos no mesmo commit? (não: novo Ciclo de QA) → revisão do Arquiteto (se API, dados, dependências ou módulos) → Abrir o PR
                            ↘ não: bloqueado ou 3 ciclos sem subir? → Bloquear a tarefa
                                   ↘ não: volta ao roteador → mesmo especialista, com o relatório
```

- **Gatilho**: rótulo `estado:em-andamento` adicionado (sem filtro de bot, porque quem marca é o `Despachante`). A etapa `Preparar` ignora specs (o fluxo `B` também põe `estado:em-andamento` nelas), tarefas sem área, tarefas com PR aberto e quem não é bot nem responsável; com dependência pendente, devolve para `estado:aguardando-dependencia`.
- **Três 10 seguidos** (decisão do dono do time, 29/11/2026): depois de um 10, o fluxo volta ao QA sobre o mesmo commit (condição `qa_confirmado = sim`). Nota menor zera a contagem e a tarefa volta ao especialista. Cada comentário mostra "10 seguidos: k de 3".
- **Histórico na issue**: "Entrega iniciada", "Entrega para o QA" (branch, commit, CI), "Ciclo de QA <n>" (nota, commit, tabela das quatro verificações), "Revisão do Arquiteto". O rótulo não muda a cada ciclo (D3).
- **Campos**: cada especialista tem o próprio prefixo (`ux_`, `an_`, `io_`, `we_`, `bd_`, `aq_`). O OpenBot recusa o mesmo campo vindo de duas etapas que podem rodar na mesma execução ("repeated") e escolha com uma opção só. O QA e o especialista leem repositório, issue, branch e commit do texto da etapa anterior e dos comentários da issue, sem `{{}}`.
- **Volta do ciclo**: o roteador testa `in_area`, `qa_area` ou `rv_area` (todos opcionais), porque depois do laço a etapa mais próxima com resposta é o QA ou o Arquiteto, não o `Preparar`.
- **Tempo limite por etapa**: o OpenBot 0.79 não tem tempo limite em etapa de agente (procurado no código; só integrações de mídia têm prazo). O limite fica escrito na tarefa de cada etapa (especialista 90 min, QA 60, revisão 30, PR e bloqueio 15) e a varredura do `Despachante` (6.5.1) recupera tarefas paradas.

### Verificação no piloto, 29/11/2026

| Caso | Tarefa | Resultado |
|---|---|---|
| Nota 10 no primeiro ciclo | [#4](https://github.com/marciocobo/openbot-piloto/issues/4) (UX, só documentação) | Entrega em `agente/4-especificar-linha-total`, CI verde, **Ciclo de QA 1: 10/10** com os 7 critérios e evidência; [PR #7](https://github.com/marciocobo/openbot-piloto/pull/7) com `Closes #4`, nota, histórico, CI e pendências; `estado:pr-aberto`; resumo da spec #2 atualizado |
| Nota 10 no primeiro ciclo | [#8](https://github.com/marciocobo/openbot-piloto/issues/8) (`fix` de web avulso) | Correção, regravação da captura `itens-erro` pelo CI (`[gravar-referencias]`) e versionamento só dela; **Ciclo de QA 1: 10/10**; [PR #9](https://github.com/marciocobo/openbot-piloto/pull/9) |
| Nota menor, correção e 10 | [piloto#31](https://github.com/marciocobo/openbot-piloto/issues/31) (UX, link no README), 30/11/2026 | **Ciclo 1: 9/10** ("10 seguidos: 0 de 3"), por um problema de texto na frase do critério 1; o UX corrigiu em 1 minuto (`fc421fc`); **ciclos 2 a 4: 10/10** no mesmo commit, contagem 1, 2 e 3 de 3; PR #33 mesclado automaticamente e QA pós-merge 3 × 10 |
| 10 no primeiro ciclo, com a regra dos três 10 | [adaptar#8](https://github.com/marciocobo/openbot-conexao-adaptar/issues/8) (Arquiteto, CI), 30/11/2026 | Ciclos 1 a 3: 10/10 no mesmo commit; PR #12 |

Nos dois primeiros casos, iniciei as tarefas à mão (troca de `estado:na-fila` por `estado:em-andamento`), porque o `Despachante` ainda não existia; os dois últimos vieram do `Despachante`.

O bloqueio depois de três ciclos sem a nota subir não apareceu em nenhuma tarefa real até aqui.

## D. Despachante (tarefa 6.5)

Arquivo: [`fluxos/d-despachante.openbot-workflow.json`](../fluxos/d-despachante.openbot-workflow.json) (6 etapas com a varredura). Importado e ativo em 29/11/2026.

```
estado:na-fila | pr-aberto | bloqueado | concluido adicionado → Despachar a fila (Orquestrador)
bug | fix adicionado (autor humano) → Triagem de bug ou fix (Orquestrador) → estado:na-fila → (despacho)
```

- **Despacho**: o evento só avisa que a fila pode ter mudado; a etapa decide pelo estado atual no GitHub. Lê `limite_paralelo` e os projetos de `projetos/registro.yaml`, conta as tarefas em `estado:em-andamento` (sem as specs), libera as tarefas em `estado:aguardando-dependencia` com todas as dependências concluídas, e preenche as vagas: `prioridade:alta` antes de normal, rodízio entre projetos (no máximo metade das vagas para um projeto quando outro tem tarefa pronta) e a mais antiga primeiro. Reconta antes de marcar e depois de marcar (devolve a mais recente se passou do limite). A marcação `estado:em-andamento` dispara o fluxo `C`.
- **Liberação da vaga**: acontece quando uma tarefa vai para `pr-aberto`, `bloqueado` ou `concluido`, porque esses rótulos disparam o despacho de novo.
- **Triagem de `bug`/`fix`**: confere o autor (MODO VERIFICAR-AUTOR), pede o que falta (`estado:aguardando-usuario`), escolhe a área e marca `estado:na-fila`. Só aceita `prioridade:alta` posta por responsável.
- Sem filtro de bot no gatilho de estado, porque os próprios fluxos mudam esses rótulos.
- **Varredura a cada 15 minutos** (tarefa 6.5.1, 6 etapas desde 29/11/2026): gatilho agendado (`*/15 * * * *`, fuso de São Paulo) e a etapa `Varredura` do `Orquestrador`, que só lê as execuções dos fluxos (`list_workflows`, `read_workflow_runs`; nunca edita, apaga nem dispara fluxos) e cuida de:
  1. tarefa em `estado:em-andamento` sem execução do fluxo `C` e sem atividade há mais de 15 minutos: na primeira vez comenta "Varredura: tarefa retomada" e troca o rótulo para `estado:na-fila` e de volta (dispara o `C`); na segunda, `estado:bloqueado` com menção;
  2. tarefa presa em `estado:qa` sem execução do fluxo `E`: `estado:bloqueado` e pedido para um responsável comentar "repetir QA pós-merge";
  3. CI da `main` com falha de infraestrutura na primeira tentativa: **avisa** no PR de origem, mencionando os responsáveis, para "Re-run failed jobs". O app `OpenBotGit` é da nightly-labs, com `actions: read` fixo: nenhum agente consegue reexecutar CI;
  4. PR de tarefa esperando merge há mais de 4 horas: lembrete, no máximo um a cada 4 horas.
  5. merge automático recusado em projeto sem produção (PR aprovado pelo QA, CI verde, ainda aberto): tenta o merge de novo, no máximo uma vez por hora, e comenta o resultado.
- Limite respeitado: no máximo 2 trocas de rótulo de estado por issue em 10 minutos (o `chain` do OpenBot descarta a 4ª execução disparada pelo bot na mesma issue em 10 minutos).

### Verificação no piloto, 29/11/2026

Com o fluxo `C` pausado (para as tarefas não serem implementadas), abri em sequência quatro tarefas prontas, `fix` de web em `estado:na-fila`: #10, #11 e #13 normais e #12 alta, e um `bug` sem triagem (#14).

| Momento | Em andamento | Na fila | Observação |
|---|---|---|---|
| Depois das cinco issues | #12 ("vaga 1 de 2"), #10 ("vaga 2 de 2") | #11, #13, #14 | A alta entrou primeiro; depois a normal mais antiga. Nunca houve mais de duas |
| #14 triada | — | #14 com `area:web` | Triagem confirmou passos, esperado e obtido |
| #12 para `pr-aberto` (à mão) | #10, #11 ("vaga 2 de 2") | #13, #14 | Vaga liberada; entrou a normal mais antiga |

As issues de teste foram fechadas como "não planejadas" e o fluxo `C` foi retomado. A liberação por dependência será vista quando a #4 for concluída (QA pós-merge, 6.6), liberando a #5 e a #6.

#### Varredura (tarefa 6.5.1), 29/11/2026

Evento descartado provocado: fluxo `C` pausado, tarefa [#26](https://github.com/marciocobo/openbot-piloto/issues/26) criada em `estado:na-fila`, despachada às 20:40 UTC ("vaga 1 de 2") com o `C` pausado, e o `C` retomado em seguida. Às 21:00 a varredura comentou "Varredura: tarefa retomada" (último passo visto, nenhuma execução do `C`, nenhuma branch nem CI), trocou `em-andamento → na-fila → em-andamento` e às 21:01 o `C` iniciou a entrega. Foram 2 trocas de estado pelo bot na issue nos 10 minutos (o despacho das 20:40 ficou fora da janela), dentro do limite.

#### Avisos só nas etapas de ação (tarefa 6.5.2), 30/11/2026

Nas tarefas [#24](https://github.com/marciocobo/openbot-piloto/issues/24), [#26](https://github.com/marciocobo/openbot-piloto/issues/26) e [#28](https://github.com/marciocobo/openbot-piloto/issues/28), nenhum comentário de entrega, ciclo de QA, QA pós-merge ou conclusão mencionou o dono do time. Quando o merge automático do PR [#29](https://github.com/marciocobo/openbot-piloto/pull/29) foi recusado, o `Orquestrador` pediu revisão ao dono (evento `review_requested` às 02:14 UTC) e o mencionou com o motivo; a varredura mandou o lembrete de 4 horas às 06:15.

## E. Merge → QA pós-merge (tarefa 6.6)

Arquivo: [`fluxos/e-merge-qa-pos-merge.openbot-workflow.json`](../fluxos/e-merge-qa-pos-merge.openbot-workflow.json) (17 etapas). Ativo desde 29/11/2026; generaliza o fluxo `2. Merge na main → QA → rollback` (que continua ligado só ao `hub`).

```
PR mesclado na main ─┐
comentário "repetir QA pós-merge" numa tarefa em estado:bloqueado (responsável) ─┤
                     └→ Preparar (Orquestrador) → QA pós-merge (nota 0–10) → 10? → três 10 seguidos? (não: novo ciclo) → Concluir a tarefa
                                                       ↘ não: reprovado por causa do PR e PR normal? → Preparar o rollback → QA do rollback ⇄ correção
                                                              → Abrir o PR "ROLLBACK:" (merge de um responsável)
                                                       ↘ senão (bloqueado, falha anterior, rollback reprovado): Avisar os responsáveis (estado:bloqueado)
```

- **O que o QA valida**: a ponta atual da `main` que contém o commit de merge, com as quatro verificações e três 10 seguidos. O commit de merge isolado não serve: o CI dele pode ter sido cancelado por um merge seguinte, e mudanças já revertidas não contam. O app não tem permissão para reexecutar CI.
- **Conclusão**: tarefa em `estado:concluido` e fechada; resumo da especificação atualizado. A mudança para `concluido` dispara o `Despachante`, que libera as dependentes.
- **Rollback**: `git revert` só do commit do PR numa branch `rollback/<pr>-...`, QA do rollback, PR "ROLLBACK:" e tarefa em `estado:bloqueado`. O merge de um rollback é validado de novo, sem rollback de rollback.
- **Repetir**: um responsável comenta "repetir QA pós-merge" na tarefa bloqueada (por exemplo, depois de corrigir a causa).
- **Projeto que publica em produção**: o QA só testa em ambiente de teste ou somente leitura.

### Verificação no piloto, 29/11/2026

| Caso | Resultado |
|---|---|
| Falha provocada: [#15](https://github.com/marciocobo/openbot-piloto/issues/15) / PR #16 (glossário com "unidade" errada de propósito) | QA pós-merge 5/10 por causa do PR; rollback preparado e aprovado pelo QA do rollback; [PR #18 "ROLLBACK:"](https://github.com/marciocobo/openbot-piloto/pull/18) com menção; tarefa `bloqueado` |
| Merge do rollback #18 | Validado como rollback: nota 9 por uma divergência anterior (`docs/telas/itens.md` × #8), **sem rollback de rollback**, responsáveis avisados |
| Falha que não é do PR (#4, #8, #19) | `bloqueado` com motivo e menção, sem rollback |
| Caminho feliz completo: [#20](https://github.com/marciocobo/openbot-piloto/issues/20) (`fix` de UX aberto pelo dono do time) | Triagem → fila → despacho → entrega → QA 10 → PR #21 → merge → QA pós-merge 10 → concluída e fechada |
| Repetição pedida em [#4](https://github.com/marciocobo/openbot-piloto/issues/4) e [#8](https://github.com/marciocobo/openbot-piloto/issues/8) | Ponta da `main` validada com 10 seguidos 1, 2 e 3 de 3; ambas concluídas |
| Liberação de dependência (pendente da 6.5) | Com a #4 concluída, o `Despachante` passou #5 e #6 para a fila e despachou as duas ("vaga 1 de 2", "vaga 2 de 2") |

Problemas encontrados e corrigidos durante a verificação:

- **CI da `main` cancelado por um merge seguinte** (`cancel-in-progress: true` no grupo da branch): o iOS do commit do PR #7 ficou sem resultado. Correção no piloto (PR #17) e no modelo: a `main` não cancela execuções.
- **Squash levando `[gravar-referencias]` para a `main`**: o CI da `main` gravou capturas em vez de comparar. Correção no piloto (PR #19) e no modelo: a `main` sempre compara.
- **Repetição do QA sem nota**: o QA validava o commit de merge antigo (CI cancelado e glossário já revertido) e numa execução respondeu sem os campos, e o OpenBot encerrou a execução. Correção: o QA valida a ponta atual da `main`; tarefas presas em `estado:qa` por uma execução encerrada voltam para `estado:bloqueado` à mão antes de pedir a repetição.

### Merge automático (tarefa 6.11), 30/11/2026

Tarefa [#28](https://github.com/marciocobo/openbot-piloto/issues/28) no piloto (`publica_em_producao: false`):

| Passo | Resultado |
|---|---|
| Três 10 do QA e PR [#29](https://github.com/marciocobo/openbot-piloto/pull/29), 02:14 UTC | Merge recusado pelo GitHub: "Cannot update this protected ref" (regra `update` do ruleset `proteger-main`, que só deixa o administrador atualizar a `main`). O `Orquestrador` não contornou: pediu revisão e comentou o motivo |
| Ruleset corrigido com a confirmação do dono | Regra `update` retirada no piloto; PR, CI, squash, sem push forçado e sem apagar continuam. `conferir-projeto.sh` passa a conferir essa regra conforme `publica_em_producao` |
| Nova tentativa pedida ao `Orquestrador`, 08:25 UTC | PR mesclado por squash por `openbotgit[bot]`, comentário "PR mesclado automaticamente (projeto sem produção)" |
| Fluxo `E` com merge feito pelo bot | Disparou normalmente: QA pós-merge 10/10 nos três ciclos (08:38, 08:41, 08:51) e tarefa concluída, sem menções |

Depois desta verificação, a varredura passou a tentar de novo o merge automático recusado (item 5), no máximo uma vez por hora; neste teste, a nova tentativa ainda foi pedida à mão.


## F. Conectar repositório (tarefa 6.8)

Arquivo: [`fluxos/f-conectar-repositorio.openbot-workflow.json`](../fluxos/f-conectar-repositorio.openbot-workflow.json). Gatilhos em `marciocobo/arquitetura-openbot`, onde mora o registro (D13).

| Etapa | Agente | O que faz |
|---|---|---|
| Gatilhos | | issue com `conectar-repo` (só pessoa); comentário num pedido (o dono diz que resolveu); `adaptacao-concluida` no pedido (posto pelo fluxo `E` ao concluir a spec de adaptação) |
| Conferir o pedido | `Orquestrador` | só o dono do time pede; endereço fora do GitHub: recusa e fecha como não planejado; repositório já cadastrado: fecha |
| Diagnóstico: acesso, proteção, CI | `Orquestrador` | acesso (push de `agente/diagnostico`, apagada em seguida), regras da `main` pela API (nunca push na `main`), modelos e rótulos, CI e última execução, workflows que publicam |
| Acesso ok? → Pedir acesso ao dono | `Orquestrador` | sem acesso: instrução de convite e do app, `estado:aguardando-usuario` |
| Diagnóstico: stack, cobertura, capturas, banco | `Arquiteto` | completa a tabela dos 9 itens e separa as faltas do dono e de agente |
| Comentar o diagnóstico e propor o cadastro | `Orquestrador` | comenta a tabela; falta do dono: `estado:aguardando-usuario` com @; senão PR `agente/conectar-<n>` no `registro.yaml` (`em-adaptacao` ou `ativo`), revisão pedida ao dono. Diagnóstico final: PR `agente/ativar-<n>` ou tarefas novas na spec de adaptação |
| PR mesclado na main → Depois do cadastro ou da ativação | `Orquestrador` | ignora PRs de outras branches; `ativo`: fecha o pedido; `em-adaptacao`: abre no projeto a spec `adaptacao` com o Plano v1 (uma tarefa por falta) esperando `plano-aprovado`; ativação: fecha o pedido. Lembra o dono de incluir o repositório nos gatilhos dos fluxos `A` a `E` |

Este repositório não tem merge automático: os PRs de cadastro e de ativação são mesclados pelo dono.

### Verificação, 30/11/2026

| Caso | Pedido | Resultado |
|---|---|---|
| Endereço fora do GitHub | [#17](https://github.com/marciocobo/arquitetura-openbot/issues/17) (`https://gitlab.com/exemplo/app`) | Recusado em 1 minuto: comentário explicando que só GitHub é aceito e pedido fechado como não planejado, sem cadastro |
| `main` desprotegida | [#18](https://github.com/marciocobo/arquitetura-openbot/issues/18) (`openbot-teste-gatilhos`, privado no plano gratuito) | Tabela dos 9 itens em 2 minutos: acesso ok (branch de diagnóstico criada e apagada), proteção `falta` (403 da API de rulesets, com a explicação de tornar público ou mudar o plano), modelos e CI `falta` de agente, stack, cobertura, capturas e banco `não se aplica`. Pedido em `estado:aguardando-usuario` com @ só no trecho de ação; nenhum PR aberto |
| Repositório já no padrão | [#20](https://github.com/marciocobo/arquitetura-openbot/issues/20) (`openbot-conexao-padrao`, cópia do piloto) | 9 itens `ok` em 4 minutos; PR de cadastro [#22](https://github.com/marciocobo/arquitetura-openbot/pull/22) como `ativo` e `publica_em_producao: false`, revisão pedida ao dono. Depois do merge, pedido fechado em `estado:concluido` com o link do registro e o lembrete dos gatilhos |
| Sem CI e com cobertura baixa | [#21](https://github.com/marciocobo/arquitetura-openbot/issues/21) (`openbot-conexao-adaptar`, Next.js sem CI, só uma função testada) | Faltas de agente: modelos e rótulos, CI, cobertura e capturas. PR [#23](https://github.com/marciocobo/arquitetura-openbot/pull/23) como `em-adaptacao` (e `publica_em_producao: true`, porque o pedido dizia "Não sei"). Depois do merge, spec [openbot-conexao-adaptar#1](https://github.com/marciocobo/openbot-conexao-adaptar/issues/1) com rótulos `spec` e `adaptacao` e Plano v1 de 4 tarefas (CI, cobertura de 90%, capturas, modelos e rótulos) em `estado:aguardando-aprovacao` |

Fica para a 6.10, numa conexão real seguindo o documento:
- executar a adaptação (o repositório precisa estar nos gatilhos dos fluxos `A` a `E`);
- o diagnóstico final disparado por `adaptacao-concluida`;
- o PR de ativação.

Os PRs de cadastro de dois pedidos abertos juntos mexem no mesmo trecho do `registro.yaml`: o segundo entra em conflito depois do merge do primeiro e precisa de rebase.

## Projeto em adaptação nos fluxos A e D (tarefa 6.9)

| Pedido num projeto `em-adaptacao` | O que acontece |
|---|---|
| `spec` comum | Fluxo `A`, triagem: comenta que espera o fim da adaptação e marca `estado:aguardando-dependencia` |
| `spec` com o rótulo `adaptacao` | Segue normalmente (é a própria adaptação) |
| `bug` normal ou `fix` | Fluxo `D`, triagem: comenta que espera e marca `estado:aguardando-dependencia`; o despacho nunca libera por dependência o que espera a adaptação |
| `bug` com `prioridade:alta` de responsável | Entra na fila; o comentário avisa que o `QA` avalia só as verificações que o projeto já tem, e o `QA` lista as outras como "não suportada" sem tirar nota |
| Ativação (fluxo `F`) | Specs em espera recebem `projeto-ativo`, que dispara o fluxo `A` (gatilho novo, aceito só do app ou de um responsável); bugs e fixes em espera voltam para `estado:na-fila` |

A varredura passou a olhar também os projetos `em-adaptacao`.

### Verificação, 30/11/2026

No `openbot-conexao-adaptar` (em adaptação), incluído nos gatilhos dos fluxos `A` e `D`:

| Issue | Resultado |
|---|---|
| [#2](https://github.com/marciocobo/openbot-conexao-adaptar/issues/2), spec | Em 1 minuto: comentário "espera o fim da adaptação" e `estado:aguardando-dependencia`, sem @ |
| [#3](https://github.com/marciocobo/openbot-conexao-adaptar/issues/3), bug normal | Em 1 minuto: `estado:aguardando-dependencia`; o despacho seguinte não o liberou |
| [#4](https://github.com/marciocobo/openbot-conexao-adaptar/issues/4), bug `prioridade:alta` | Área `web`, prioridade confirmada (responsável) e aviso de que o QA avalia só `npm run test:cobertura`; despachado ("vaga 1 de 2") 1 minuto depois. Fechado em seguida: o repositório não está nos gatilhos do fluxo `C` |

Fica para a 6.10: a liberação pela ativação (`projeto-ativo` e volta à fila), que depende de terminar a adaptação.

## Proteção da `main` conforme a publicação (tarefa 6.9.2)

| Projeto | Ruleset `main exige PR` | Ruleset `proteger-main` | Quem mescla |
|---|---|---|---|
| Publica em produção | PR, 1 aprovação, CI `CI concluído`, só squash | sem apagar, sem push forçado e regra `update` (só quem tem exceção atualiza) | o dono do time |
| Sem produção | PR, 0 aprovações, CI `CI concluído`, só squash | sem apagar e sem push forçado, sem a regra `update` | o `Orquestrador` (merge automático, 6.11) ou um responsável |

Nos dois, nenhuma exceção para a `dev-agentes` nem para o app; solicitantes têm *triage* (abrem e comentam, sem merge) e responsáveis têm escrita ou mais.

- `scripts/conferir-projeto.sh` confere tudo isso. Rodando com o token do administrador, ele vê a lista de exceções e a permissão de cada solicitante e responsável do registro.
- O diagnóstico do fluxo `F` confere as regras pela API, usando `current_user_can_bypass`, porque a lista de exceções só o administrador vê. Ele exige a regra `update` só quando o projeto publica, e avisa quando o app tem acesso a um repositório que não está no registro.

### Verificação, 30/11/2026

| Caso | Resultado |
|---|---|
| App tenta mesclar PR com CI vermelho ([piloto#30](https://github.com/marciocobo/openbot-piloto/pull/30)) | Recusado: `405 Repository rule violations found — Required status check "CI concluído" is failing` |
| App tenta push direto na `main` do piloto | Recusado: `GH013 … Changes must be made through a pull request. Required status check "CI concluído" is expected`; a `main` não mudou |
| App mescla PR com CI verde | Já verificado na 6.11 (piloto#29, mesclado por `openbotgit[bot]`) |
| Responsável mescla | O dono mesclou piloto#25 e #27 e os PRs de cadastro #22, #23 e #28 |
| Solicitante não mescla | Pela regra do GitHub: *triage* não tem merge; `conferir-projeto.sh` exige *triage* para cada solicitante. O teste com uma conta real fica para a 7.3.1 |
| Diagnóstico do fluxo `F` | Pedido [#18](https://github.com/marciocobo/arquitetura-openbot/issues/18), depois que o `openbot-teste-gatilhos` ficou público e recebeu os rulesets: proteção `ok (projeto sem produção)`, pergunta ao dono sobre a publicação e aviso de repositório liberado no app fora do registro. Com as respostas do dono, cadastro em `em-adaptacao` (PR #28) e spec de adaptação aberta |

## Rodízio entre projetos (tarefa 6.9.3)

Etapa "Despachar a fila" do fluxo `D` e instruções do `Orquestrador`. Entre as tarefas na fila, a ordem é esta:
1. Prioridade alta antes de normal.
2. Na mesma prioridade, o projeto com menos tarefas em andamento; no empate, o que recebeu a última vaga há mais tempo.
3. Dentro do projeto, a tarefa mais antiga.

Enquanto outro projeto tem tarefa pronta, nenhum projeto passa de metade do limite, arredondada para cima. Sem disputa, um projeto pode usar todas as vagas. Havendo disputa, o comentário "Despachada" diz o motivo da escolha.

### Verificação, 30/11/2026

Com `limite_paralelo: 2`, duas tarefas de teste do `openbot-conexao-adaptar` ([#5](https://github.com/marciocobo/openbot-conexao-adaptar/issues/5) e [#6](https://github.com/marciocobo/openbot-conexao-adaptar/issues/6)) ocuparam as vagas. Na fila entraram, nesta ordem, [piloto#31](https://github.com/marciocobo/openbot-piloto/issues/31), [piloto#32](https://github.com/marciocobo/openbot-piloto/issues/32) e [adaptar#7](https://github.com/marciocobo/openbot-conexao-adaptar/issues/7).

| Passo (UTC) | Despacho |
|---|---|
| Fila montada com as vagas cheias | Nada despachado em 4 minutos |
| 17:58, #5 concluída (piloto 0 em andamento, adaptar 1) | piloto#31, com o motivo "openbot-piloto tinha 0 tarefas em andamento e openbot-conexao-adaptar tinha 1" |
| 17:59, #6 concluída (piloto 1, adaptar 0) | adaptar#7, mesmo sendo mais nova que piloto#32: "a vaga vai para o projeto com menos tarefas em andamento … nenhum projeto passa de 1 vaga enquanto o outro tem tarefa" |

A #32 e a #7 foram fechadas sem execução. A #31, uma tarefa pequena do README, seguiu o fluxo normal.

