#!/usr/bin/env bash
# Confere se um repositório de projeto segue o cadastro de docs/novo-projeto.md.
# Só lê (gh api); não altera nada. Uso: scripts/conferir-projeto.sh dono/repo
set -uo pipefail

repo="${1:?uso: $0 dono/repo}"
raiz="$(cd "$(dirname "$0")/.." && pwd)"
falhas=0

ok()   { printf '  ok    %s\n' "$1"; }
erro() { printf '  FALHA %s\n' "$1"; falhas=$((falhas + 1)); }
confere() { if [ "$2" = "$3" ]; then ok "$1"; else erro "$1 (esperado: $3; obtido: $2)"; fi; }

echo "Conferindo $repo"

confere "repositório público (rulesets no plano gratuito)" \
  "$(gh api "repos/$repo" -q .visibility)" "public"

regras="$(gh api "repos/$repo/rulesets" -q '[.[] | select(.enforcement=="active") | .name] | sort | join(",")')"
confere "rulesets ativos" "$regras" "main exige PR,proteger-main"
for id in $(gh api "repos/$repo/rulesets" -q '.[].id'); do
  nome="$(gh api "repos/$repo/rulesets/$id" -q .name)"
  alvo="$(gh api "repos/$repo/rulesets/$id" -q '.conditions.ref_name.include | join(",")')"
  [ "$alvo" = "~DEFAULT_BRANCH" ] && alvo="refs/heads/main"  # a main é a branch padrão
  confere "ruleset '$nome' vale para a main" "$alvo" "refs/heads/main"
  extras="$(gh api "repos/$repo/rulesets/$id" -q '[.bypass_actors[] | select(.actor_type != "RepositoryRole")] | length')"
  confere "ruleset '$nome' sem exceção para conta ou app" "$extras" "0"
done
confere "PR exige 1 aprovação e só squash" \
  "$(gh api "repos/$repo/rulesets/$(gh api "repos/$repo/rulesets" -q '.[] | select(.name=="main exige PR") | .id')" \
     -q '.rules[] | select(.type=="pull_request") | "\(.parameters.required_approving_review_count) \(.parameters.allowed_merge_methods | join(","))"')" \
  "1 squash"
confere "main exige o check 'CI concluído'" \
  "$(gh api "repos/$repo/rulesets/$(gh api "repos/$repo/rulesets" -q '.[] | select(.name=="main exige PR") | .id')" \
     -q '[.rules[] | select(.type=="required_status_checks") | .parameters.required_status_checks[].context] | join(",")')" \
  "CI concluído"

esperados="$(python3 -I -c 'import json,sys; print(",".join(sorted(r["name"] for r in json.load(open(sys.argv[1]))["rotulos"])))' \
  "$raiz/modelos/repo-projeto/labels.json")"
existentes="$(gh label list -R "$repo" --limit 200 --json name -q '[.[].name] | sort | join(",")')"
faltando="$(python3 -I -c 'import sys; a=set(sys.argv[1].split(",")); b=set(sys.argv[2].split(",")); print(",".join(sorted(a-b)))' "$esperados" "$existentes")"
confere "rótulos de labels.json presentes" "${faltando:-nenhum faltando}" "nenhum faltando"

for arquivo in .github/ISSUE_TEMPLATE/spec.yml .github/ISSUE_TEMPLATE/bug.yml .github/ISSUE_TEMPLATE/fix.yml \
               .github/workflows/ci.yml AGENTS.md config/cobertura-exclusoes.txt \
               scripts/resumo-cobertura.py scripts/cobertura-ios.py; do
  if gh api "repos/$repo/contents/$arquivo" -q .name >/dev/null 2>&1; then ok "arquivo $arquivo na main"; else erro "arquivo $arquivo ausente na main"; fi
done

politica="$(gh api "repos/$repo/environments/producao" -q '"\(.deployment_branch_policy.custom_branch_policies) \(.deployment_branch_policy.protected_branches)"' 2>/dev/null)"
confere "environment producao com política própria de branches" "$politica" "true false"
confere "producao aceita só a main" \
  "$(gh api "repos/$repo/environments/producao/deployment-branch-policies" -q '[.branch_policies[] | "\(.type):\(.name)"] | join(",")' 2>/dev/null)" \
  "branch:main"

confere "dev-agentes colaboradora com escrita, sem administração" \
  "$(gh api "repos/$repo/collaborators/dev-agentes/permission" -q '"\(.user.permissions.push) \(.user.permissions.admin)"' 2>/dev/null)" \
  "true false"

echo
echo "Manual (a API não mostra com o token do gh): o repositório está na instalação do app OpenBotGit."
if [ "$falhas" -eq 0 ]; then echo "Tudo certo."; else echo "$falhas falha(s)."; exit 1; fi
