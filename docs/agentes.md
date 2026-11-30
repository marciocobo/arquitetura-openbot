# Agentes do time no OpenBot

Tarefa 3.7. Os oito agentes foram criados em 28/11/2026 no OpenBot 0.79.0 pela interface web. Os agentes que já existiam (`Dev`, `QA`, o orquestrador do Telegram e os de outros usos) não foram alterados.

## Agentes criados

| Agente no OpenBot | Arquivo | Modelo | Esforço | Instruções (caracteres) |
|---|---|---|---|---|
| `Agent-Orquestrador` | [`orquestrador.md`](../agentes/orquestrador.md) | Claude Opus 5.5 | Alto | 11.938 |
| `Agent-Arquiteto` | [`arquiteto.md`](../agentes/arquiteto.md) | Claude Opus 5.5 | Alto | 7.681 |
| `Agent-UX` | [`ux.md`](../agentes/ux.md) | Claude Sonnet 5.5 | Alto | 6.195 |
| `Agent-Android` | [`android.md`](../agentes/android.md) | Claude Sonnet 5.5 | Alto | 6.455 |
| `Agent-iOS` | [`ios.md`](../agentes/ios.md) | Claude Sonnet 5.5 | Alto | 6.505 |
| `Agent-Web` | [`web.md`](../agentes/web.md) | Claude Sonnet 5.5 | Alto | 6.347 |
| `Agent-Backend/Dados` | [`backend-dados.md`](../agentes/backend-dados.md) | Claude Sonnet 5.5 | Alto | 6.907 |
| `Agent-QA (time)` | [`qa.md`](../agentes/qa.md) | Claude Sonnet 5.5 | Alto | 7.919 |

- Nomes com o prefixo `Agent-` (pedido do dono do time em 28/11/2026, mesmo padrão do `Agent-Polo`). Nas instruções e nas specs os papéis continuam sem o prefixo (`Orquestrador`, `QA`...).
- O `QA` do time se chama `Agent-QA (time)` para não se confundir com o `QA` atual, que continua nos fluxos do `hub` até a migração (D8, D10).
- Demais configurações ficaram no padrão do OpenBot, conferido no `Orquestrador`: permissões "Acesso completo", pastas "Todos os arquivos", memória do OpenBot ligada, "Mostrar o plano antes de tarefas longas" e "O agente inicia novos chats" desligados (assim o agente não para esperando resposta numa etapa de fluxo).
- Conversas em paralelo por agente (D4): o OpenBot não mostra esse ajuste por agente na interface web; vale o padrão do servidor, "Parallel threads per agent" = 4, acima do mínimo de 2. Execuções simultâneas no servidor: 8 (`docs/plataforma.md`, 1.2).

## Como as instruções são guardadas

- Cada agente guarda as instruções no próprio `AGENTS.md` (Configurações do agente → Instruções → Editar), com limite de 32.000 caracteres.
- O texto é gerado por `python3 scripts/montar-instrucoes.py <papel>`: o bloco de [`_regras-comuns.md`](../agentes/_regras-comuns.md) seguido do bloco do papel. A fonte de verdade é este repositório; o OpenBot recebe uma cópia.
- Na criação, o tamanho do texto no editor foi conferido contra o gerado pelo script antes de salvar.

## Como atualizar um agente

1. Altere `agentes/<papel>.md` ou `agentes/_regras-comuns.md` por PR e rode `python3 -m unittest discover -s scripts/testes`.
2. Depois do merge: `python3 scripts/montar-instrucoes.py <papel> | pbcopy` (mudança nas regras comuns: repita para os oito).
3. No OpenBot web: agente → Configurações do agente → Instruções → Editar → selecionar tudo → colar → Salvar.

Cuidado observado na criação: a primeira resposta de um agente recém-criado recarrega o painel e descarta uma edição de instruções ainda não salva. Espere a primeira mensagem do agente aparecer antes de editar.

## Ainda não verificado

- Comportamento dos agentes em etapas de fluxo: fica para os grupos 6 e 7 (fluxos e testes de ponta a ponta no piloto).
- A tarefa 3.7 não liga os agentes a nenhum fluxo; até o grupo 6, eles só respondem quando alguém conversa com eles diretamente. Cada um recebeu, na criação, a mensagem de boas-vindas do OpenBot (pulada).
