#!/usr/bin/env bash
# Cria ou atualiza num repositório os rótulos do time (design D9), lidos de modelos/repo-projeto/labels.json.
#
# Uso: scripts/aplicar-rotulos.sh dono/repositorio [--simular]
#   --simular  só mostra o que faria, sem chamar o GitHub.
#
# Requer gh autenticado com permissão de escrita em issues no repositório e python3.
# Não apaga rótulos que não estão na lista.
set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 || ( $# -eq 2 && "$2" != "--simular" ) ]]; then
  sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'
  exit 1
fi
repo="$1"
simular="${2:-}"
if [[ ! "$repo" =~ ^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$ ]]; then
  echo "ERRO repositório deve ser dono/nome: $repo" >&2
  exit 1
fi

raiz="$(cd "$(dirname "$0")/.." && pwd)"
arquivo="$raiz/modelos/repo-projeto/labels.json"

python3 -I -c '
import json, sys
dados = json.load(open(sys.argv[1], encoding="utf-8"))
for r in dados["rotulos"]:
    print("\t".join((r["name"], r["color"], r["description"])))
' "$arquivo" | while IFS=$'\t' read -r nome cor descricao; do
  if [[ "$simular" == "--simular" ]]; then
    echo "simular: $nome #$cor — $descricao"
  else
    gh label create "$nome" --repo "$repo" --color "$cor" --description "$descricao" --force >/dev/null
    echo "ok: $nome"
  fi
done
