#!/usr/bin/env python3
"""Cobertura de linhas do app iOS a partir do xcresult (xccov), com mínimo de 90% (design D6).

Uso: cobertura-ios.py caminho/Resultado.xcresult [alvo]
Ignora os arquivos listados para o módulo "iosApp" em config/cobertura-exclusoes.txt (tipo "arquivo").
Sem nenhuma linha medida depois das exclusões, não reprova (o app só tem pontos de entrada).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

MINIMO = 90.0
RAIZ = Path(__file__).resolve().parents[1]


def exclusoes() -> set[str]:
    nomes = set()
    for linha in (RAIZ / "config" / "cobertura-exclusoes.txt").read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        partes = [p.strip() for p in linha.split("|")]
        if len(partes) != 4 or not partes[3]:
            raise SystemExit(f"Exclusão sem justificativa: {linha}")
        if partes[0] == "iosApp" and partes[1] == "arquivo":
            nomes.add(partes[2])
    return nomes


def main(argumentos: list[str]) -> int:
    resultado = argumentos[0]
    alvo = argumentos[1] if len(argumentos) > 1 else "iosApp.app"
    relatorio = json.loads(subprocess.check_output(["xcrun", "xccov", "view", "--report", "--json", resultado]))
    ignorar = exclusoes()
    cobertas = total = 0
    for target in relatorio.get("targets", []):
        if target.get("name") != alvo:
            continue
        for arquivo in target.get("files", []):
            if arquivo["name"] in ignorar:
                continue
            cobertas += arquivo["coveredLines"]
            total += arquivo["executableLines"]
    if total == 0:
        texto, ok = f"| iosApp | 0 de 0 | sem linhas medidas (só pontos de entrada) | — |", True
    else:
        percentual = 100.0 * cobertas / total
        ok = percentual >= MINIMO
        texto = f"| iosApp | {cobertas} de {total} | {percentual:.1f}% | {'✅' if ok else '❌'} |"
    tabela = "### Cobertura unitária (iOS)\n\n| Módulo | Linhas cobertas | Cobertura | Mínimo 90% |\n|---|---|---|---|\n" + texto + "\n"
    print(tabela)
    destino = os.environ.get("GITHUB_STEP_SUMMARY")
    if destino:
        with open(destino, "a", encoding="utf-8") as saida:
            saida.write(tabela)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
