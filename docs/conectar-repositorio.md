# Conectar um repositório ao time

Tarefa 6.10. Como pedir que o time de agentes passe a atender um repositório que já existe, o que o diagnóstico confere, o que só o dono do time resolve e quanto tempo leva. O fluxo `F` faz o trabalho (design D13; etapas em [`fluxos.md`](fluxos.md#f-conectar-repositório-tarefa-68)).

Para criar um projeto do zero, siga [`novo-projeto.md`](novo-projeto.md).

## 1. Antes de pedir (dono do time)

| Passo | Como |
|---|---|
| Repositório público | No plano gratuito, repositório privado não aceita ruleset. Nada de segredos, IPs ou dados reais nele |
| Acesso da `dev-agentes` | `gh api -X PUT repos/dono/repo/collaborators/dev-agentes -f permission=push` (nunca administração); a conta `dev-agentes` aceita o convite |
| App `OpenBotGit` | GitHub → **Settings → Applications → OpenBotGit → Configure → Repository access**: inclua o repositório. Sem isso o push dos agentes recebe 403 |
| Proteção da `main` | Copie os rulesets do piloto ([`novo-projeto.md`](novo-projeto.md#2-proteger-a-main)). Se a `main` **não** publica em produção, tire a regra `update` do `proteger-main` e deixe 0 aprovações, para o merge automático (tabela em [`fluxos.md`](fluxos.md#proteção-da-main-conforme-a-publicação-tarefa-692)) |

Pode pedir sem fazer esses passos: o diagnóstico aponta o que falta e espera você.

## 2. Pedir

Abra uma issue no `arquitetura-openbot` com o modelo **Conectar repositório**. Só o dono do time pode pedir.

| Campo | O que pôr |
|---|---|
| Repositório | `dono/nome`, só GitHub |
| Plataformas | Marque as que valem, ou deixe em branco para o diagnóstico detectar |
| Stack | Opcional. Stack fora do padrão exige ADR |
| Publica em produção? | Sim, Não ou "Não sei". Na dúvida, o projeto entra como se publicasse: nenhum merge automático |
| Responsáveis | Contas que aprovam plano, confirmam prioridade alta e mesclam. Em branco: só o dono |
| Solicitantes | Contas que abrem spec, bug e fix (permissão *triage*) |

## 3. O diagnóstico

Somente leitura: o único push é o da branch `agente/diagnostico`, para testar o acesso, apagada em seguida. O `Orquestrador` comenta no pedido uma tabela com os 9 itens, cada um `ok`, `falta` ou `não se aplica`:

| Item | Quem confere | Falta de quem |
|---|---|---|
| 1. Acesso da `dev-agentes` e do app | `Orquestrador` | dono |
| 2. Proteção da `main`, conforme a publicação | `Orquestrador` | dono |
| 3. Modelos de issue e rótulos | `Orquestrador` | agentes (adaptação) |
| 4. CI com o job `CI concluído` | `Orquestrador` | agentes |
| 5. Workflows que publicam a partir da `main` | `Orquestrador` | informa o campo `publica_em_producao` |
| 6. Stack | `Arquiteto` | agentes, ou ADR do dono |
| 7. Cobertura de 90% | `Arquiteto` | agentes |
| 8. Capturas de tela de referência | `Arquiteto` | agentes |
| 9. Banco e migrações | `Arquiteto` | agentes |

Fora da tabela, o diagnóstico avisa quando o app tem acesso a um repositório que não está no registro.

## 4. O que só o dono resolve

- **Acesso ou proteção (itens 1 e 2):** o pedido fica em `estado:aguardando-usuario` com @ seu. Resolva e comente no pedido. O diagnóstico é refeito.
- **Respostas a perguntas** (publicação, plataformas): responda num comentário.
- **Merge do PR de cadastro** (`agente/conectar-<n>`) e do PR de ativação (`agente/ativar-<n>`): mexem no `registro.yaml`, que o `CODEOWNERS` reserva ao dono.
- **Incluir o repositório nos gatilhos** dos fluxos no OpenBot, logo depois do cadastro. Na tela de cada fluxo, abra o seletor **Repositórios** do gatilho e marque o repositório:

  | Fluxo | Gatilhos |
  |---|---|
  | A. Spec → Plano | os três |
  | B. Plano aprovado → Tarefas | o único |
  | C. Entrega | o único |
  | D. Despachante | os dois |
  | E. Merge → QA pós-merge | os dois |

  Atualize também o campo `repositories` dos mesmos nós em `fluxos/*.json`, num PR.
- **Aprovar o Plano** da spec de adaptação com o rótulo `plano-aprovado`.

## 5. Depois do cadastro

- **Sem faltas:** o projeto entra como `ativo` e o pedido é fechado.
- **Com faltas de agente:** o projeto entra como `em-adaptacao` e o `Orquestrador` abre no projeto a spec com os rótulos `spec` e `adaptacao` e o Plano v1, uma tarefa por falta. Ela espera o `plano-aprovado`.

Durante a adaptação:
- specs comuns, bugs e fixes esperam em `estado:aguardando-dependencia`;
- só o bug com `prioridade:alta` aberto por um responsável entra na fila, e o `QA` avalia apenas as verificações que o projeto já tem.

As tarefas da adaptação seguem os fluxos `B`, `C` e `E` como qualquer outra. Ao concluir a spec, o fluxo `E` põe `adaptacao-concluida` no pedido, e o `Orquestrador` refaz o diagnóstico:
- **Tudo `ok`:** PR de ativação. Depois do merge, as specs em espera recebem `projeto-ativo`, que as manda para o fluxo `A`; bugs e fixes voltam para `estado:na-fila`.
- **Ainda falta algo:** tarefas novas na mesma spec.

## 6. Quanto tempo leva

| Etapa | Tempo medido |
|---|---|
| Pedido recusado (fora do GitHub) | 1 minuto |
| Diagnóstico com os 9 itens | 2 a 4 minutos |
| Refazer o diagnóstico depois do seu comentário | 2 a 4 minutos |
| Spec de adaptação depois do merge do cadastro | 1 a 3 minutos |
| Adaptação e ativação | ver a verificação abaixo |

O tempo que conta de verdade é o seu: os merges, os gatilhos e a aprovação do Plano.

## Verificação

Pendente: conexão real do `openbot-conexao-adaptar` seguindo este documento.
