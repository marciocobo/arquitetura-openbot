# Visão geral do fluxo de desenvolvimento

Da especificação aberta no GitHub até a tarefa concluída na `main`: os seis fluxos do OpenBot (o F conecta o projeto antes do primeiro pedido), o agente que age em cada momento e os pontos em que o time espera pelo dono do time. Detalhe de cada fluxo em [`fluxos.md`](fluxos.md); dos agentes, em [`agentes.md`](agentes.md). Estado em 30/11/2026. A mesma visão em página, com o desenho em raias por papel: [`visao-geral.html`](visao-geral.html) (abra o arquivo no navegador).

## O caminho inteiro

```mermaid
flowchart LR
  subgraph A["A · Spec → Plano"]
    spec([Você abre a spec]) --> triagem[Orquestrador: triagem]
    triagem --> pareceres[Arquiteto e UX: pareceres]
    pareceres --> plano[Orquestrador: plano vN]
  end
  subgraph B["B · Tarefas"]
    aprova{{"① Você aprova o plano<br/>rótulo plano-aprovado"}} --> tarefas[Orquestrador: cria as tarefas]
  end
  subgraph D["D · Despachante"]
    bugfix([Você abre bug ou fix]) --> triagemD[Orquestrador: triagem]
    triagemD --> despacha[Orquestrador: despacha<br/>até 2 em paralelo]
    varredura[Orquestrador: varredura<br/>a cada 15 min] -.-> despacha
  end
  subgraph C["C · Entrega"]
    implementa[Especialista: implementa<br/>branch, testes, CI] --> qa[QA: ciclo com nota 0–10]
    qa -- "nota < 10: volta" --> implementa
    qa -- "3 × 10 seguidos" --> revisao[Arquiteto: revisão<br/>quando mexe em API, dados ou módulos]
    revisao --> pr[Orquestrador: abre o PR]
  end
  subgraph E["E · Pós-merge"]
    merge{{"② Você mescla o PR<br/>só em projeto com produção"}} --> qapm[QA pós-merge<br/>ponta da main]
    qapm -- "3 × 10" --> conclui[Orquestrador: conclui a tarefa<br/>e libera dependentes]
    qapm -- "falha do PR" --> rb[Orquestrador: prepara rollback] --> rbqa[QA do rollback] --> rbmerge{{"③ Você mescla o rollback<br/>só em projeto com produção"}}
    rbqa -. "sem produção: Orquestrador mescla" .-> qapm
  end
  plano -- "ajuste: comentário" --> plano
  plano --> aprova
  tarefas -- "estado:na-fila" --> despacha
  despacha -- "estado:em-andamento" --> implementa
  pr --> merge
  pr -. "sem produção: Orquestrador mescla com CI verde" .-> qapm
  conclui -- "vaga livre" --> despacha

  classDef voce fill:#fdecd6,stroke:#b35c00,color:#7a3e00,font-weight:bold;
  classDef risco stroke:#b3261e;
  class aprova,merge,rbmerge voce;
  class rb,rbqa risco;
```

Os hexágonos são os únicos pontos em que o time para e espera por você; ② e ③ só existem em projeto que publica em produção. No piloto e nos demais projetos sem produção, o Orquestrador mescla sozinho (setas tracejadas). A revisão do Arquiteto só entra quando a tarefa mexe em API, dados, dependências ou módulos; sem ela, o PR abre direto depois dos três 10.

## Antes de tudo: conectar o projeto (fluxo F)

```mermaid
flowchart LR
  pedido([Você abre conectar-repo]) --> diag[Orquestrador + Arquiteto:<br/>diagnóstico de 9 itens]
  diag -- "falta sua" --> voce[Você resolve e comenta] --> diag
  diag -- "sem falta sua" --> cad[Orquestrador: PR de cadastro]
  cad --> m1{{"⑤ Você mescla o cadastro"}}
  m1 -- "sem falta" --> ativo([ativo])
  m1 -- "em-adaptacao" --> adapt[Spec de adaptação<br/>uma tarefa por falta]
  adapt --> plano{{"① Você aprova o plano<br/>caminho normal A → E"}}
  plano -- "spec concluída" --> final[Diagnóstico final + PR de ativação]
  final --> m2{{"⑤ Você mescla a ativação"}} --> ativo
  classDef voce fill:#fdecd6,stroke:#b35c00,color:#7a3e00,font-weight:bold;
  class m1,m2,plano voce;
```

Durante a adaptação, spec comum, bug normal e fix esperam em `aguardando-dependencia`; só a spec de adaptação e o bug com `prioridade:alta` de responsável andam (o QA avalia só o que o projeto já tem). Na ativação, as specs recebem `projeto-ativo` (o fluxo A planeja) e bugs e fixes voltam à fila. Depois do cadastro, você inclui o repositório nos gatilhos dos fluxos A a E no OpenBot.

## Onde o time espera por você

Todas as aprovações acontecem no GitHub, por rótulo, merge ou comentário. Nenhum fluxo usa o nó de aprovação do OpenBot.

| Ponto | Quando | Como você aprova | O que acontece depois |
|---|---|---|---|
| ① Plano | O fluxo A comentou "Plano vN" na spec | Rótulo `plano-aprovado`. Para ajustar, comente o que mudar e sai uma versão nova | O fluxo B cria as tarefas filhas com área, dependências e critérios |
| ② Merge do PR | A tarefa teve três 10 seguidos no QA e está em `estado:pr-aberto` | Só em projeto com produção: revisa e mescla (squash; CI verde exigido). Sem produção, o Orquestrador mescla | O fluxo E valida a `main`; com três 10, a tarefa é concluída e as dependentes saem da espera |
| ③ Merge do rollback | O QA pós-merge reprovou a `main` por causa do PR | Só em projeto com produção: revisa e mescla o PR "ROLLBACK:". Sem produção, o Orquestrador mescla | O fluxo E valida a `main` de novo, sem rollback de rollback |
| ④ Decisões | Tarefa em `estado:bloqueado`, `prioridade:alta` pedida por quem não é responsável, troca de stack ou de banco | Responde na issue. Depois de resolver um bloqueio de pós-merge, comente `repetir QA pós-merge`. CI vermelho por rede: "Re-run failed jobs" (o app só tem `actions: read`) | O fluxo volta do ponto em que parou |
| ⑤ Registro | O fluxo F abriu o PR de cadastro ou de ativação | Mescla o PR no `arquitetura-openbot` (o `CODEOWNERS` exige você no `projetos/registro.yaml`) | O projeto entra no registro ou passa a ativo |

**Merge automático, desde 30/11/2026:** nos projetos que não publicam em produção, como o piloto, o PR com três 10 e o rollback aprovado pelo QA entram sozinhos, pelo Orquestrador, com o CI verde; se o GitHub recusar, ele pede a sua revisão. Os pontos ② e ③ ficam só para os projetos que publicam, como o `hub`. A aprovação do plano (①) continua sua em todos os projetos.

**Fora do fluxo do time:** os PRs da construção do próprio sistema no `arquitetura-openbot` são mesclados pelo Claude Code depois de validar, até a construção terminar (tarefa 8.4); os que mexem no registro continuam com você.

## Os agentes e o momento de cada um

| Agente | Modelo | Fluxos | Momento | O que faz |
|---|---|---|---|---|
| `Orquestrador` | Opus 5.5 | A a F | Começo e fim de cada fluxo, e a cada 15 min | Confere autor e registro, faz a triagem, monta o plano, cria as tarefas, despacha a fila (até 2 em paralelo, prioridade alta primeiro, rodízio entre projetos), abre o PR e, sem produção, faz o merge, conclui tarefa e spec, prepara o rollback, avisa os responsáveis e faz a varredura |
| `Arquiteto` | Opus 5.5 | A, C, F | Diagnóstico de projeto novo; parecer no plano; revisão antes do PR quando a tarefa mexe em API, dados, dependências ou módulos | Parecer técnico e ADR, contrato de API, PostgreSQL, módulos. Implementa tarefas da área arquitetura |
| `UX` | Sonnet 5.5 | A, C | Parecer de telas no plano; primeira tarefa quando há tela nova ou alterada | Especificação em `docs/telas`: tokens, medidas, os quatro estados e acessibilidade. É a referência do QA nas capturas |
| `Android` · `iOS` | Sonnet 5.5 | C | Tarefa da área despachada | Kotlin Multiplatform com Compose; capturas com Roborazzi e swift-snapshot-testing |
| `Web` | Sonnet 5.5 | C | Tarefa da área despachada | Next.js com TypeScript, Vitest e capturas com Playwright |
| `Backend/Dados` | Sonnet 5.5 | C | Tarefa da área despachada | Ktor, PostgreSQL, migrações e contrato em `openapi` |
| `QA` | Sonnet 5.5 | C, E | Depois de cada entrega, de cada merge e no rollback | Critérios, capturas, regressivo e CI com cobertura ≥ 90%; nota de 0 a 10. Só aprova com **três 10 seguidos** no mesmo commit |

Os especialistas trabalham só pelo Git, numa branch `agente/<n>-…`. Ninguém faz push na `main`. Só o Orquestrador mescla, e só em projeto sem produção.

## Estados de uma tarefa

```mermaid
stateDiagram-v2
  direction LR
  [*] --> na_fila: criada pelo fluxo B ou pela triagem
  na_fila --> em_andamento: Despachante
  em_andamento --> pr_aberto: três 10 no QA
  pr_aberto --> qa: merge
  qa --> concluido: três 10 no pós-merge
  aguardando_dependencia --> na_fila: dependências concluídas
  em_andamento --> bloqueado
  qa --> bloqueado
  bloqueado --> em_andamento: você decide
```

`aguardando-usuario` fica até você responder. Os ciclos de QA ficam como comentários na issue ("Ciclo de QA 2 — 10 seguidos: 2 de 3"), que é o histórico das notas.

## Na prática: a spec #2 do piloto

- **28/11:** o fluxo A fez o plano v1; você pediu um ajuste, saiu o v2 e você aprovou. O fluxo B criou T1 (UX), T2 (Android e iOS, depende da T1) e T3 (web, depende da T1).
- **29/11, 00:06:** a T1 abriu o PR com nota 10. O pós-merge travou duas vezes pelo CI, não pelo código, até três 10 às 11:34.
- **11:37:** o Despachante liberou T2 e T3 juntas ("vaga 1 de 2", "vaga 2 de 2"). T3 abriu PR às 11:53, T2 às 12:30, ambas com três 10.
- **14:59:** com a última tarefa concluída, o Orquestrador escreveu o resumo final, mencionou você e fechou a spec.

No caminho todo você abriu a spec, pediu um ajuste, aprovou o plano e mesclou três PRs. Com o merge automático, hoje seriam só as três primeiras.
