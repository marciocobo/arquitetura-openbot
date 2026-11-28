#!/usr/bin/env python3
"""Monta o texto de instruções de um agente para colar no OpenBot.

O texto é o bloco ```text da seção "## Instruções" de agentes/_regras-comuns.md seguido do
bloco do papel em agentes/<papel>.md.

Uso:
    python3 scripts/montar-instrucoes.py <papel>     imprime o texto (ex.: orquestrador, backend-dados)
    python3 scripts/montar-instrucoes.py --todos     confere todos os papéis e mostra o tamanho

Sai com 1 se faltar o bloco, se houver bloco repetido ou se o texto passar do limite do OpenBot.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
AGENTES = RAIZ / "agentes"
COMUNS = "_regras-comuns"
# Limite de agentInstructionsFile em packages/contracts/src/input-limits.ts do OpenBot 0.79.0.
LIMITE_OPENBOT = 32_000
PAPEIS = ("orquestrador", "arquiteto", "ux", "android", "ios", "web", "backend-dados", "qa")


class ErroDeMontagem(Exception):
    pass


def bloco_de_instrucoes(texto: str, nome: str) -> str:
    """Devolve o único bloco ```text da seção '## Instruções'.

    Lê linha a linha: títulos dentro de blocos de código (por exemplo, o formato do plano)
    não encerram a seção.
    """
    na_secao = achou_secao = capturando = False
    cerca: str | None = None
    blocos: list[list[str]] = []
    for linha in texto.splitlines():
        if cerca is None:
            m = re.match(r"^(```+|~~~+)(.*)$", linha)
            if m:
                cerca = m.group(1)
                capturando = na_secao and m.group(2).strip() == "text"
                if capturando:
                    blocos.append([])
                continue
            if re.match(r"^#{1,2} ", linha):
                na_secao = linha.strip() == "## Instruções"
                achou_secao = achou_secao or na_secao
        elif linha.strip() == cerca:
            cerca = None
            capturando = False
        elif capturando:
            blocos[-1].append(linha)
    if cerca is not None:
        raise ErroDeMontagem(f"{nome}: bloco de código sem fechamento")
    if not achou_secao:
        raise ErroDeMontagem(f"{nome}: seção '## Instruções' não encontrada")
    if len(blocos) != 1:
        raise ErroDeMontagem(f"{nome}: a seção '## Instruções' deve ter exatamente um bloco ```text (tem {len(blocos)})")
    return "\n".join(blocos[0]).strip()


def ler(nome: str, pasta: Path = AGENTES) -> str:
    caminho = pasta / f"{nome}.md"
    if not caminho.is_file():
        raise ErroDeMontagem(f"{caminho.name}: arquivo não encontrado")
    return bloco_de_instrucoes(caminho.read_text(encoding="utf-8"), caminho.name)


def montar(papel: str, pasta: Path = AGENTES) -> str:
    texto = ler(COMUNS, pasta) + "\n\n" + ler(papel, pasta) + "\n"
    if len(texto) > LIMITE_OPENBOT:
        raise ErroDeMontagem(f"{papel}: {len(texto)} caracteres, acima do limite de {LIMITE_OPENBOT} do OpenBot")
    return texto


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip())
        return 1
    try:
        if argv[1] == "--todos":
            for papel in PAPEIS:
                print(f"OK {papel}: {len(montar(papel))} caracteres (limite {LIMITE_OPENBOT})")
            return 0
        sys.stdout.write(montar(argv[1]))
        return 0
    except ErroDeMontagem as erro:
        print(f"ERRO {erro}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
