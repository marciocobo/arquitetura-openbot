# CI do modelo de repositório de projeto

Tarefas 4.3 a 4.4. O workflow está em [`modelos/repo-projeto/.github/workflows/ci.yml`](../modelos/repo-projeto/.github/workflows/ci.yml) e foi verificado no piloto `marciocobo/openbot-piloto` em 28/11/2026.

## Jobs

| Job | Roda em | Quando | O que faz |
|---|---|---|---|
| `O que mudou` | Ubuntu | sempre | Filtro de caminhos (`dorny/paths-filter`). |
| `Android e shared` | Ubuntu | `shared/`, `androidApp/`, Gradle, `config/`, `scripts/` ou o CI mudaram, ou na `main` | Testes do `shared`, capturas Roborazzi, cobertura Kover, APK de debug. |
| `iOS` | macOS | `shared/` ou `iosApp/` mudaram, ou na `main` | Framework do `shared`, XcodeGen, `xcodebuild test`, capturas `swift-snapshot-testing`, cobertura `xccov`. |
| `Web` | Ubuntu | `web/`, `config/` ou o CI mudaram, ou na `main` | Tipos, Vitest com cobertura, `next build`, capturas Playwright. |
| `Backend com PostgreSQL` | Ubuntu + `postgres:17` | `server/` ou `openapi/` mudaram, ou na `main` | Testes unitários, migrações Flyway num banco vazio e testes de integração, cobertura Kover. |
| `CI concluído` | Ubuntu | sempre | Único check exigido pela regra da `main`: falha se algum job falhou ou foi cancelado; jobs pulados não bloqueiam. |

- Cobertura: mínimo de 90% de linhas por módulo, exclusões só em `config/cobertura-exclusoes.txt` com justificativa. O percentual vai para o resumo da execução (`scripts/resumo-cobertura.py`).
- Capturas: quatro estados (principal, vazio, carregando, erro) com dados fixos e API simulada. Referências versionadas; commit com `[gravar-referencias]` grava novas e publica nos artefatos `referencias-*`. Capturas e diferenças vão nos artefatos `android`, `ios` e `web`.
- Sem segredos nem environment no CI; permissão `contents: read`.

## Verificação no piloto

| Tarefa | O que foi feito | Resultado | Execução |
|---|---|---|---|
| 4.3 | Esqueleto completo, comparação das capturas | verde nos cinco jobs | [46190561025](https://github.com/marciocobo/openbot-piloto/actions/runs/46190561025) |
| 4.3.1 | Migração `V2` usando coluna inexistente | vermelho: `FlywayMigrateException` nos testes de integração | [46191491240](https://github.com/marciocobo/openbot-piloto/actions/runs/46191491240) |
| 4.3.2 | Classe sem teste no `shared` | vermelho: `shared` 88,6% (39 de 44); `server` e `web` 100% verdes na mesma execução | [46192278215](https://github.com/marciocobo/openbot-piloto/actions/runs/46192278215) |
| 4.3.3 | Cor do botão "Tentar de novo" trocada | vermelho nos três: web 6.178 pixels diferentes; iOS 98,0% iguais (mínimo 99%); Android `erro` diferente. As imagens de diferença marcam só o botão | [46191491240](https://github.com/marciocobo/openbot-piloto/actions/runs/46191491240) |
| 4.3.3 | Duas execuções sem mudança de tela | sem diferença | [46188371674](https://github.com/marciocobo/openbot-piloto/actions/runs/46188371674), [46190561025](https://github.com/marciocobo/openbot-piloto/actions/runs/46190561025) |
| 4.4 | Job na branch `agente/0-teste-producao` pedindo o environment `producao` | negado antes de qualquer passo: "is not allowed to deploy to producao due to environment protection rules" | [46191534416](https://github.com/marciocobo/openbot-piloto/actions/runs/46191534416) |

| 5.1 | Primeira execução na `main` do piloto, depois do merge do esqueleto (PR #1) | verde nos seis jobs | [46195019161](https://github.com/marciocobo/openbot-piloto/actions/runs/46195019161) |

As branches de teste (`teste/vermelhos`, `teste/cobertura`, `agente/0-teste-producao`) foram apagadas depois.

## Observações

- Uma execução de gravação falhou no Android por erro de download do Robolectric (`MavenArtifactFetcher`); a seguinte passou sem mudança. Se repetir, vale fixar o cache dos artefatos do Robolectric.
- O job iOS leva cerca de 9 minutos; os demais, 2 a 4.
- O Mac do dono do time não tem JDK: o CI é o compilador das partes Kotlin.
