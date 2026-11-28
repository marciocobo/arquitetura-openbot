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
