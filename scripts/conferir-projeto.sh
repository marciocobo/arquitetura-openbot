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
# Aprovações exigidas: 0 em projeto sem produção (merge automático do Orquestrador, D14),
# 1 nos demais ou quando o projeto ainda não está no registro.
publica="$(python3 -I -c '
import importlib.util, sys
spec = importlib.util.spec_from_file_location("reg", sys.argv[1]); reg = importlib.util.module_from_spec(spec); sys.modules["reg"] = reg; spec.loader.exec_module(reg)
dados = reg.ler_registro(open(sys.argv[2], encoding="utf-8").read())
p = [p for p in (dados.get("projetos") or []) if p.get("repositorio") == sys.argv[3]]
print("nao-cadastrado" if not p else ("true" if p[0].get("publica_em_producao") else "false"))
' "$raiz/scripts/validar-registro.py" "$raiz/projetos/registro.yaml" "$repo")"
case "$publica" in
  false) aprovacoes=0 ;;
  true|nao-cadastrado) aprovacoes=1 ;;
  *) erro "não consegui ler publica_em_producao de $repo no registro"; aprovacoes=1 ;;
esac
confere "PR exige $aprovacoes aprovação(ões) e só squash (publica_em_producao: $publica)" \
  "$(gh api "repos/$repo/rulesets/$(gh api "repos/$repo/rulesets" -q '.[] | select(.name=="main exige PR") | .id')" \
     -q '.rules[] | select(.type=="pull_request") | "\(.parameters.required_approving_review_count) \(.parameters.allowed_merge_methods | join(","))"')" \
  "$aprovacoes squash"
# Restringir atualizações (regra update) só em projeto com produção: sem ela, quem tem escrita
# mescla PR com CI verde, o que o merge automático do Orquestrador precisa (D14).
update="$(gh api "repos/$repo/rulesets/$(gh api "repos/$repo/rulesets" -q '.[] | select(.name=="proteger-main") | .id')" \
  -q '[.rules[] | select(.type=="update")] | length')"
if [ "$publica" = "false" ]; then
  confere "proteger-main sem restringir atualizações (merge automático)" "$update" "0"
else
  confere "proteger-main restringe atualizações (merge só de quem tem bypass)" "$update" "1"
fi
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

# Pessoas do registro (D14, 6.9.2): solicitantes com triage (abrem e comentam, sem merge);
# responsáveis com escrita ou mais (fazem merge). O dono do time é o administrador.
pessoas="$(python3 -I -c '
import importlib.util, sys
spec = importlib.util.spec_from_file_location("reg", sys.argv[1]); reg = importlib.util.module_from_spec(spec); sys.modules["reg"] = reg; spec.loader.exec_module(reg)
dados = reg.ler_registro(open(sys.argv[2], encoding="utf-8").read())
p = [p for p in (dados.get("projetos") or []) if p.get("repositorio") == sys.argv[3]]
if p:
    for c in p[0].get("solicitantes") or []: print("solicitante", c)
    for c in p[0].get("responsaveis") or []: print("responsavel", c)
' "$raiz/scripts/validar-registro.py" "$raiz/projetos/registro.yaml" "$repo")"
while read -r papel conta; do
  [ -n "$conta" ] || continue
  perm="$(gh api "repos/$repo/collaborators/$conta/permission" -q '.role_name' 2>/dev/null || echo sem-acesso)"
  if [ "$papel" = solicitante ]; then
    confere "solicitante $conta com triage (sem merge)" "$perm" "triage"
  else
    case "$perm" in write|maintain|admin) ok "responsável $conta pode fazer merge ($perm)" ;; *) erro "responsável $conta sem permissão de merge (obtido: $perm)" ;; esac
  fi
done <<< "$pessoas"

echo
echo "Manual (a API não mostra com o token do gh): o repositório está na instalação do app OpenBotGit."
if [ "$falhas" -eq 0 ]; then echo "Tudo certo."; else echo "$falhas falha(s)."; exit 1; fi
