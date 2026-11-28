# AGENTS.md

Convenções deste projeto para o time de agentes do OpenBot (modelo: troque os trechos entre `<>` e apague o que não se aplica). As regras gerais (Git, segredos, papéis, contrato de saída) estão nas instruções de cada agente; aqui está só o que é deste repositório.

## Projeto

- <Uma frase sobre o produto e o público.> Repositório público: nunca escreva aqui dados reais, segredos ou detalhes de infraestrutura.
- Stack de referência (mudança só por ADR em `docs/adr/`): Kotlin Multiplatform com Compose Multiplatform, web em Next.js com TypeScript, backend Ktor com PostgreSQL.
- O contrato entre apps e backend é [`openapi/openapi.yaml`](openapi/openapi.yaml). Mude o contrato e a implementação no mesmo commit.

## Módulos

| Pasta | Área | O que tem |
|---|---|---|
| `shared/` | `android`, `ios` | Domínio, dados, rede e telas compartilhadas. `commonMain` com a lógica (stores MVI); `ui/` só com composições sem lógica. |
| `androidApp/` | `android` | Ponto de entrada Android e testes de captura de tela (Roborazzi). |
| `iosApp/` | `ios` | Ponto de entrada iOS (SwiftUI + tela do `shared`) e capturas (`swift-snapshot-testing`). Projeto gerado por XcodeGen (`project.yml`). |
| `web/` | `web` | Next.js. Lógica fora de `src/app/`; páginas em `src/app/` sem lógica. Capturas com Playwright. |
| `server/` | `backend` | API Ktor, migrações Flyway em `src/main/resources/db/migration/`, testes de integração com PostgreSQL em `src/integrationTest/`. |
| `config/cobertura-exclusoes.txt` | todas | Única lista de exclusões de cobertura, cada uma com justificativa aprovada pelo `Arquiteto`. |

## Comandos

O CI (`.github/workflows/ci.yml`) é a fonte de verdade. O container dos agentes pode não ter JDK, Node ou Xcode: rode o que der e confira o CI do commit.

| O quê | Comando |
|---|---|
| Testes do `shared` | `gradle :shared:jvmTest` (Gradle 8.13, JDK 17) |
| Capturas Android (comparar) | `gradle :androidApp:verifyRoborazziDebug` |
| Cobertura Kotlin | `gradle :shared:koverVerify :server:koverVerify` e relatórios `koverXmlReport` |
| APK de debug | `gradle :androidApp:assembleDebug` |
| Backend | `gradle :server:test` (unitários) e `gradle :server:integrationTest` (precisa de PostgreSQL: `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`) |
| iOS (só macOS) | `gradle :shared:linkDebugFrameworkIosSimulatorArm64`, `cd iosApp && xcodegen`, depois `xcodebuild test -project iosApp/iosApp.xcodeproj -scheme iosApp -destination 'platform=iOS Simulator,name=<iPhone>'` |
| Web | `cd web && npm ci && npm run lint && npm run test:cobertura && npm run build && npm run test:capturas` |

## Regras do projeto

- **Cobertura unitária ≥ 90%** em cada módulo afetado (linhas). Testes de integração, UI e capturas não contam. Exclusão nova só em `config/cobertura-exclusoes.txt`, no formato `modulo | pacote, classe ou arquivo | padrão | justificativa`, e com aprovação do `Arquiteto` na issue.
- **Telas** nos quatro estados (principal, vazio, carregando e erro), conforme a especificação do `UX` em `docs/telas/`. Lógica de tela fica no store/estado, coberta por teste unitário.
- **Capturas de tela**: as referências ficam versionadas (`androidApp/src/test/screenshots/`, `iosApp/iosAppTests/__Snapshots__/`, `web/testes-e2e/*-snapshots/`). Mudou uma tela de propósito? Faça um commit com `[gravar-referencias]` na mensagem: o CI grava as capturas e as publica nos artefatos `referencias-android`, `referencias-ios` e `referencias-web`. Confira as imagens, copie-as para as pastas acima num commit normal e diga no resumo quais referências mudaram. O `QA` confere a mudança.
- **Banco**: só PostgreSQL. Uma migração por mudança, aditiva, nunca editando migração já mesclada (convenções em `modelos/convencoes-postgresql.md` do `arquitetura-openbot`). Seeds e testes só com dados fictícios.
- **Publicação**: o environment `producao` só aceita a `main`; branches `agente/*` não alcançam segredos de produção. Não altere workflows de publicação nem o environment.
