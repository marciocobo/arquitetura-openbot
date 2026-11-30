# Cadastrar um projeto novo

Tarefa 4.5. Passo a passo para criar um repositório de projeto que o time de agentes consiga usar. Foi seguido no piloto `marciocobo/openbot-piloto` em 28/11/2026. Quem faz é o dono do time, com a conta administradora; nenhum passo é feito pelos agentes.

`dono/repo` abaixo é o novo repositório.

## 1. Criar o repositório

```bash
gh repo create dono/repo --public --description "<uma frase>"
```

- **Público**: no plano gratuito, repositório privado não aceita ruleset nem proteção de branch (`docs/plataforma.md`, D14). Por isso nada de dados reais, segredos ou detalhes de infraestrutura no repositório.

## 2. Proteger a `main`

Copie os dois rulesets do `arquitetura-openbot`: `main exige PR` (1 aprovação, só *squash*) e `proteger-main` (sem atualização direta, exclusão ou push forçado). Só o administrador contorna; nenhuma exceção para a `dev-agentes` nem para o app.

```bash
for id in $(gh api repos/marciocobo/arquitetura-openbot/rulesets -q '.[].id'); do
  gh api repos/marciocobo/arquitetura-openbot/rulesets/$id \
    -q '{name, target, enforcement, conditions, rules, bypass_actors}' \
  | gh api -X POST repos/dono/repo/rulesets --input -
done
```

**Projeto sem produção** (`publica_em_producao: false` no registro): o `Orquestrador` mescla sozinho os PRs de tarefa e de rollback aprovados pelo QA (merge automático, D14). Para isso, o ruleset `main exige PR` exige 0 aprovações e sem aprovação extra para mudanças não atribuídas (feitas pelo bot), mantendo PR obrigatório, CI e só squash. Aplicado no piloto em 30/11/2026:

```bash
id=$(gh api repos/dono/repo/rulesets -q '.[] | select(.name=="main exige PR") | .id')
gh api repos/dono/repo/rulesets/$id \
  -q '{name, target, enforcement, conditions, bypass_actors, rules: [.rules[] | if .type=="pull_request" then (.parameters.required_approving_review_count=0 | .parameters.require_extra_approval_for_unattributed_changes=false) else . end]}' \
  | gh api -X PUT repos/dono/repo/rulesets/$id --input -
```

Tire também a regra "Restrict updates" (`update`) do ruleset `proteger-main`: com ela, só quem tem bypass (o administrador) atualiza a `main`, e o merge do `Orquestrador` é recusado com "Cannot update this protected ref". Continuam valendo sem apagar e sem push forçado.

```bash
id=$(gh api repos/dono/repo/rulesets -q '.[] | select(.name=="proteger-main") | .id')
gh api repos/dono/repo/rulesets/$id \
  -q '{name, target, enforcement, conditions, bypass_actors, rules: [.rules[] | select(.type!="update")]}' \
  | gh api -X PUT repos/dono/repo/rulesets/$id --input -
```

Projeto que publica em produção fica com 1 aprovação e com a regra `update`, e o merge é do dono do time.

Depois exija o CI verde para mesclar: o check `CI concluído` (último job do `ci.yml`, que só passa se nenhum job falhou ou foi cancelado; jobs pulados por caminho não bloqueiam). `15368` é o GitHub Actions.

```bash
id=$(gh api repos/dono/repo/rulesets -q '.[] | select(.name=="main exige PR") | .id')
gh api repos/dono/repo/rulesets/$id \
  -q '{name, target, enforcement, conditions, bypass_actors, rules: (.rules + [{"type":"required_status_checks","parameters":{"strict_required_status_checks_policy":false,"do_not_enforce_on_create":false,"required_status_checks":[{"context":"CI concluído","integration_id":15368}]}}])}' \
  | gh api -X PUT repos/dono/repo/rulesets/$id --input -
```

## 3. Rótulos

```bash
scripts/aplicar-rotulos.sh dono/repo --simular   # confere antes
scripts/aplicar-rotulos.sh dono/repo
```

Cria ou atualiza os rótulos de [`modelos/repo-projeto/labels.json`](../modelos/repo-projeto/labels.json) (D9). Não apaga os rótulos padrão do GitHub.

## 4. Environment `producao`

Só a `main` publica e só ela alcança segredos de produção (D14). Branches `agente/*` têm o acesso negado.

```bash
echo '{"deployment_branch_policy":{"protected_branches":false,"custom_branch_policies":true}}' \
  | gh api -X PUT repos/dono/repo/environments/producao --input -
gh api -X POST repos/dono/repo/environments/producao/deployment-branch-policies -f name=main -f type=branch
```

Segredos de publicação, quando houver, vão em **Settings → Environments → producao**, nunca em segredos do repositório.

## 5. Acesso dos agentes

1. Convide a `dev-agentes` com escrita (nunca administração):
   `gh api -X PUT repos/dono/repo/collaborators/dev-agentes -f permission=push`.
   O convite é aceito pela conta `dev-agentes`.
2. No GitHub: **Settings → Applications → OpenBotGit → Configure → Repository access**, adicione o repositório. Sem isso o push da `dev-agentes` recebe 403 (`docs/plataforma.md`).

## 6. Primeiro PR: esqueleto e CI

Numa branch `setup/esqueleto`, copie:

| De | Para |
|---|---|
| `modelos/repo-projeto/.github/` (modelos de issue e `workflows/ci.yml`) | `.github/` |
| `modelos/repo-projeto/AGENTS.md` | `AGENTS.md`, preenchendo os trechos entre `<>` |
| `modelos/repo-projeto/config/cobertura-exclusoes.txt` | `config/` |
| `modelos/repo-projeto/scripts/` | `scripts/` |

O código inicial (`shared/`, `androidApp/`, `iosApp/`, `web/`, `server/`, `openapi/`, Gradle) vem do piloto `marciocobo/openbot-piloto`, que é o exemplo funcionando: troque o pacote `br.exemplo.piloto` e os nomes.

- Para enviar `.github/workflows/`, o `gh` precisa do escopo `workflow`: `gh auth refresh -s workflow`.
- As referências das capturas de tela são gravadas pelo CI: faça um commit com `[gravar-referencias]` na mensagem, baixe os artefatos `referencias-android`, `referencias-ios` e `referencias-web`, confira as imagens e versione-as num commit normal (ver `AGENTS.md`).
- Abra o PR, espere o CI verde (`CI concluído`) e mescle.

## 7. Conferir

```bash
scripts/conferir-projeto.sh dono/repo
```

Resultado no piloto em 28/11/2026, depois do merge do PR do esqueleto: "Tudo certo." (20 conferências).

Só lê. Confere visibilidade, rulesets (com o CI exigido e as aprovações conforme `publica_em_producao`), rótulos, arquivos do modelo na `main`, environment `producao` e a `dev-agentes` sem administração. A instalação do app (passo 5.2) é conferida à mão: a API não a mostra com o token do `gh`.

## 8. Registrar

Inclua o projeto em `registro.yaml` (tarefa 5.2) e rode `python3 scripts/validar-registro.py`.
