#!/usr/bin/env python3
"""Escreve no resumo da execução do GitHub Actions a cobertura de linhas de cada módulo.

Uso: resumo-cobertura.py [--verificar] modulo=caminho/report.xml [modulo=caminho ...]
Aceita relatório XML do Kover (formato JaCoCo) ou coverage-summary.json do Vitest. Mínimo: 90% (design D6).
Sem --verificar, só informa. Com --verificar, sai com 1 se algum módulo ficar abaixo de 90% ou sem
relatório; módulo sem nenhuma linha medida (só pontos de entrada excluídos) não reprova.
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

MINIMO = 90.0


def linhas(caminho: str) -> tuple[int, int]:
    if caminho.endswith(".json"):
        total = json.load(open(caminho, encoding="utf-8"))["total"]["lines"]
        return int(total["covered"]), int(total["total"]) - int(total["covered"])
    raiz = ET.parse(caminho).getroot()
    for contador in raiz.findall("counter"):
        if contador.get("type") == "LINE":
            return int(contador.get("covered")), int(contador.get("missed"))
    return 0, 0


def main(argumentos: list[str]) -> int:
    verificar = "--verificar" in argumentos
    argumentos = [a for a in argumentos if a != "--verificar"]
    reprovado = False
    saida = ["| Módulo | Linhas cobertas | Cobertura | Mínimo 90% |", "|---|---|---|---|"]
    for argumento in argumentos:
        modulo, caminho = argumento.split("=", 1)
        if not os.path.isfile(caminho):
            saida.append(f"| {modulo} | — | relatório não gerado | ❌ |")
            reprovado = True
            continue
        cobertas, perdidas = linhas(caminho)
        total = cobertas + perdidas
        if total == 0:
            saida.append(f"| {modulo} | 0 de 0 | sem linhas medidas | — |")
            continue
        percentual = 100.0 * cobertas / total
        reprovado = reprovado or percentual < MINIMO
        saida.append(f"| {modulo} | {cobertas} de {total} | {percentual:.1f}% | {'✅' if percentual >= MINIMO else '❌'} |")
    if verificar:
        print("REPROVADO: cobertura abaixo de 90%" if reprovado else "OK: cobertura de 90% ou mais")
    texto = "### Cobertura unitária\n\n" + "\n".join(saida) + "\n"
    print(texto)
    destino = os.environ.get("GITHUB_STEP_SUMMARY")
    if destino:
        with open(destino, "a", encoding="utf-8") as arquivo:
            arquivo.write(texto)
    return 1 if (verificar and reprovado) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
