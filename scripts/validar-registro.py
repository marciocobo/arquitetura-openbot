#!/usr/bin/env python3
"""Valida projetos/registro.yaml, o registro de projetos do time de agentes.

Uso:
    python3 scripts/validar-registro.py [caminho]   (padrão: projetos/registro.yaml)

Sai com 0 quando o registro é válido (avisos não reprovam) e com 1 quando há erros.
Roda só com a biblioteca padrão do Python 3, porque o container do OpenBot não tem pip
nem PyYAML.

O registro usa um subconjunto de YAML:
- mapas `chave: valor` e listas com `- `, indentados com espaços (sem tabulação);
- listas na mesma linha: `[a, b]` ou `[]`;
- valores: texto (com ou sem aspas), números inteiros, `true`/`false`, `null`;
- comentários com `#` no início da linha ou depois de um espaço.
Não aceita âncoras, blocos de várias linhas (`|`, `>`), mapas na mesma linha nem documentos múltiplos.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

PLATAFORMAS = ("android", "ios", "web", "backend")
SITUACOES = ("em-adaptacao", "ativo")
# Stack de referência (design.md, D7). Fora dela, o projeto precisa de `adr`.
STACK_PADRAO = {"mobile": ("kmp-compose",), "web": ("nextjs-typescript",), "backend": ("ktor", "node")}
LIMITE_PARALELO = (1, 6)

CONTA = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
REPOSITORIO = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
IDENTIFICADOR = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

CAMPOS_RAIZ = {"versao", "dono_do_time", "limite_paralelo", "projetos"}
CAMPOS_PROJETO = {
    "id", "repositorio", "plataformas", "stack", "adr", "banco", "verificacao",
    "publica_em_producao", "situacao", "responsaveis", "solicitantes",
}


class ErroDeLeitura(Exception):
    def __init__(self, linha: int, mensagem: str):
        super().__init__(f"linha {linha}: {mensagem}")


# --------------------------------------------------------------------------- leitura


@dataclass
class _Linha:
    numero: int
    recuo: int
    texto: str


def _sem_comentario(texto: str) -> str:
    aspas = None
    for i, c in enumerate(texto):
        if aspas:
            if c == aspas:
                aspas = None
        elif c in "\"'":
            aspas = c
        elif c == "#" and (i == 0 or texto[i - 1] in " \t"):
            return texto[:i].rstrip()
    return texto.rstrip()


def _linhas(conteudo: str) -> list[_Linha]:
    resultado = []
    for numero, bruta in enumerate(conteudo.splitlines(), start=1):
        if "\t" in bruta[: len(bruta) - len(bruta.lstrip())]:
            raise ErroDeLeitura(numero, "use espaços, não tabulação, para indentar")
        texto = _sem_comentario(bruta)
        if not texto.strip():
            continue
        if texto.strip() in ("---", "..."):
            raise ErroDeLeitura(numero, "o registro deve ter um único documento, sem '---'")
        resultado.append(_Linha(numero, len(texto) - len(texto.lstrip(" ")), texto.strip()))
    return resultado


def _escalar(texto: str, linha: int):
    if texto in ("|", ">") or texto.startswith(("|", ">", "&", "*", "!")):
        raise ErroDeLeitura(linha, f"construção de YAML não aceita: {texto!r}")
    if texto.startswith("{"):
        raise ErroDeLeitura(linha, "mapas na mesma linha não são aceitos; use uma chave por linha")
    if texto.startswith("["):
        if not texto.endswith("]"):
            raise ErroDeLeitura(linha, "lista na mesma linha sem ']'")
        miolo = texto[1:-1].strip()
        if not miolo:
            return []
        return [_escalar(parte.strip(), linha) for parte in _dividir_virgulas(miolo, linha)]
    if len(texto) >= 2 and texto[0] == texto[-1] and texto[0] in "\"'":
        return texto[1:-1]
    if texto[0] in "\"'":
        raise ErroDeLeitura(linha, "aspas sem fechamento")
    if texto in ("true", "false"):
        return texto == "true"
    if texto in ("null", "~"):
        return None
    if re.fullmatch(r"-?\d+", texto):
        return int(texto)
    return texto


def _dividir_virgulas(texto: str, linha: int) -> list[str]:
    partes, atual, aspas = [], "", None
    for c in texto:
        if aspas:
            atual += c
            if c == aspas:
                aspas = None
        elif c in "\"'":
            aspas = c
            atual += c
        elif c == ",":
            partes.append(atual)
            atual = ""
        elif c in "[]{}":
            raise ErroDeLeitura(linha, "listas aninhadas na mesma linha não são aceitas")
        else:
            atual += c
    partes.append(atual)
    if any(not p.strip() for p in partes):
        raise ErroDeLeitura(linha, "item vazio na lista")
    return partes


def _chave_valor(texto: str, linha: int) -> tuple[str, str]:
    m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_-]*):(?:\s+(.*))?", texto)
    if not m:
        raise ErroDeLeitura(linha, f"esperava 'chave: valor', encontrei {texto!r}")
    return m.group(1), (m.group(2) or "").strip()


def _bloco(linhas: list[_Linha], i: int, recuo: int):
    """Lê o bloco que começa em linhas[i] com o recuo dado. Devolve (valor, próximo índice)."""
    if linhas[i].texto.startswith("- ") or linhas[i].texto == "-":
        return _lista(linhas, i, recuo)
    return _mapa(linhas, i, recuo)


def _valor_da_chave(linhas: list[_Linha], i: int, recuo: int, resto: str, numero: int):
    if resto:
        return _escalar(resto, numero), i + 1
    j = i + 1
    if j < len(linhas) and linhas[j].recuo > recuo:
        return _bloco(linhas, j, linhas[j].recuo)
    # Lista no mesmo recuo da chave (estilo comum em YAML).
    if j < len(linhas) and linhas[j].recuo == recuo and linhas[j].texto.startswith("-"):
        return _lista(linhas, j, recuo)
    return None, j


def _mapa(linhas: list[_Linha], i: int, recuo: int):
    mapa: dict = {}
    while i < len(linhas) and linhas[i].recuo == recuo and not linhas[i].texto.startswith("-"):
        linha = linhas[i]
        chave, resto = _chave_valor(linha.texto, linha.numero)
        if chave in mapa:
            raise ErroDeLeitura(linha.numero, f"chave repetida: {chave}")
        mapa[chave], i = _valor_da_chave(linhas, i, recuo, resto, linha.numero)
    if i < len(linhas) and linhas[i].recuo > recuo:
        raise ErroDeLeitura(linhas[i].numero, "indentação inesperada")
    return mapa, i


def _lista(linhas: list[_Linha], i: int, recuo: int):
    lista = []
    while i < len(linhas) and linhas[i].recuo == recuo and linhas[i].texto.startswith("-"):
        linha = linhas[i]
        if linha.texto == "-":
            raise ErroDeLeitura(linha.numero, "item de lista vazio")
        if not linha.texto.startswith("- "):
            raise ErroDeLeitura(linha.numero, "use '- ' (hífen e espaço) nos itens de lista")
        conteudo = linha.texto[2:].strip()
        recuo_item = recuo + (len(linha.texto) - len(linha.texto[1:].lstrip()))
        if re.match(r"[A-Za-z_][A-Za-z0-9_-]*:(\s|$)", conteudo):
            # Item que é um mapa: a primeira chave fica na linha do hífen.
            linhas[i] = _Linha(linha.numero, recuo_item, conteudo)
            item, i = _mapa(linhas, i, recuo_item)
        else:
            item, i = _escalar(conteudo, linha.numero), i + 1
        lista.append(item)
    if i < len(linhas) and linhas[i].recuo > recuo:
        raise ErroDeLeitura(linhas[i].numero, "indentação inesperada")
    return lista, i


def ler_registro(conteudo: str):
    linhas = _linhas(conteudo)
    if not linhas:
        raise ErroDeLeitura(1, "registro vazio")
    if linhas[0].recuo != 0:
        raise ErroDeLeitura(linhas[0].numero, "a primeira chave não pode ter recuo")
    valor, i = _bloco(linhas, 0, 0)
    if i < len(linhas):
        raise ErroDeLeitura(linhas[i].numero, "conteúdo fora da estrutura do registro")
    return valor


# --------------------------------------------------------------------------- validação


@dataclass
class Resultado:
    erros: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)

    @property
    def valido(self) -> bool:
        return not self.erros


def _contas(valor, caminho: str, r: Resultado) -> list[str]:
    if valor is None:
        return []
    if not isinstance(valor, list):
        r.erros.append(f"{caminho}: deve ser uma lista de contas do GitHub")
        return []
    contas = []
    for n, conta in enumerate(valor):
        if not isinstance(conta, str) or not CONTA.fullmatch(conta):
            r.erros.append(f"{caminho}[{n}]: conta do GitHub inválida: {conta!r}")
            continue
        if conta.lower() in (c.lower() for c in contas):
            r.erros.append(f"{caminho}: conta repetida: {conta}")
            continue
        contas.append(conta)
    return contas


def _validar_projeto(p, n: int, dono: str | None, r: Resultado, vistos: dict) -> None:
    base = f"projetos[{n}]"
    if not isinstance(p, dict):
        r.erros.append(f"{base}: cada projeto deve ser um mapa de campos")
        return
    pid = p.get("id")
    if isinstance(pid, str) and pid:
        base = f"projetos[{n}] ({pid})"
    for chave in sorted(set(p) - CAMPOS_PROJETO):
        r.erros.append(f"{base}.{chave}: campo desconhecido")

    obrigatorios = ("id", "repositorio", "plataformas", "verificacao", "publica_em_producao", "situacao")
    for campo in obrigatorios:
        if p.get(campo) is None or p.get(campo) == "" or p.get(campo) == []:
            r.erros.append(f"{base}.{campo}: campo obrigatório ausente")

    if pid is not None:
        if not isinstance(pid, str) or not IDENTIFICADOR.fullmatch(pid):
            r.erros.append(f"{base}.id: use letras minúsculas, números e hífens (ex.: app-entregas)")
        elif pid in vistos["id"]:
            r.erros.append(f"{base}.id: identificador repetido")
        else:
            vistos["id"].add(pid)

    repo = p.get("repositorio")
    if repo is not None:
        if not isinstance(repo, str) or not REPOSITORIO.fullmatch(repo):
            r.erros.append(f"{base}.repositorio: use dono/nome de um repositório GitHub, sem URL")
        elif repo.lower() in vistos["repositorio"]:
            r.erros.append(f"{base}.repositorio: repositório já cadastrado em outro projeto")
        else:
            vistos["repositorio"].add(repo.lower())

    plataformas = p.get("plataformas")
    lista_plataformas: list[str] = []
    if plataformas is not None and plataformas != []:
        if not isinstance(plataformas, list):
            r.erros.append(f"{base}.plataformas: deve ser uma lista")
        else:
            for item in plataformas:
                if item not in PLATAFORMAS:
                    r.erros.append(f"{base}.plataformas: valor inválido {item!r}; use {', '.join(PLATAFORMAS)}")
                elif item in lista_plataformas:
                    r.erros.append(f"{base}.plataformas: valor repetido {item!r}")
                else:
                    lista_plataformas.append(item)

    grupos = set()
    if {"android", "ios"} & set(lista_plataformas):
        grupos.add("mobile")
    if "web" in lista_plataformas:
        grupos.add("web")
    if "backend" in lista_plataformas:
        grupos.add("backend")

    stack = p.get("stack")
    fora_do_padrao = []
    if stack is not None and not isinstance(stack, dict):
        r.erros.append(f"{base}.stack: deve ser um mapa por grupo (mobile, web, backend)")
        stack = {}
    stack = stack or {}
    for grupo in sorted(set(stack) - set(STACK_PADRAO)):
        r.erros.append(f"{base}.stack.{grupo}: grupo desconhecido; use mobile, web ou backend")
    for grupo in sorted(set(stack) & set(STACK_PADRAO) - grupos):
        r.erros.append(f"{base}.stack.{grupo}: o projeto não tem plataforma desse grupo")
    for grupo in sorted(grupos):
        valor = stack.get(grupo)
        if valor is None:
            if grupo == "backend":
                r.erros.append(f"{base}.stack.backend: obrigatório; use ktor ou node, ou outra com adr")
            else:
                r.avisos.append(f"{base}.stack.{grupo}: não informado; o time assume {STACK_PADRAO[grupo][0]}")
        elif not isinstance(valor, str) or not valor:
            r.erros.append(f"{base}.stack.{grupo}: deve ser um texto")
        elif valor not in STACK_PADRAO[grupo]:
            fora_do_padrao.append(f"{grupo}={valor}")
    adr = p.get("adr")
    if adr is not None and (not isinstance(adr, str) or not adr):
        r.erros.append(f"{base}.adr: deve ser o caminho ou o link do ADR")
    if fora_do_padrao and not adr:
        r.erros.append(f"{base}.adr: obrigatório para stack fora do padrão ({', '.join(fora_do_padrao)})")

    banco = p.get("banco")
    if "backend" in lista_plataformas:
        if banco is None:
            r.erros.append(f"{base}.banco: obrigatório com backend; o padrão é postgresql")
        elif banco != "postgresql":
            r.erros.append(f"{base}.banco: o time usa só postgresql; outro banco é decisão do dono do time")
    elif banco is not None:
        r.erros.append(f"{base}.banco: só se aplica a projetos com backend")

    verificacao = p.get("verificacao")
    if verificacao is not None and verificacao != []:
        if not isinstance(verificacao, dict):
            r.erros.append(f"{base}.verificacao: deve ser um mapa com um comando por plataforma")
        else:
            for plataforma in lista_plataformas:
                comando = verificacao.get(plataforma)
                if not isinstance(comando, str) or not comando.strip():
                    r.erros.append(f"{base}.verificacao.{plataforma}: comando ausente")
            for extra in sorted(set(verificacao) - set(lista_plataformas)):
                r.erros.append(f"{base}.verificacao.{extra}: plataforma que o projeto não tem")

    publica = p.get("publica_em_producao")
    if publica is not None and not isinstance(publica, bool):
        r.erros.append(f"{base}.publica_em_producao: use true ou false")

    situacao = p.get("situacao")
    if situacao is not None and situacao not in SITUACOES:
        r.erros.append(f"{base}.situacao: use {' ou '.join(SITUACOES)}")

    responsaveis = _contas(p.get("responsaveis"), f"{base}.responsaveis", r)
    solicitantes = _contas(p.get("solicitantes"), f"{base}.solicitantes", r)
    if not responsaveis:
        r.avisos.append(f"{base}.responsaveis: vazio; o dono do time é o único responsável")
    em_comum = {c.lower() for c in responsaveis} & {c.lower() for c in solicitantes}
    for conta in sorted(em_comum):
        r.erros.append(f"{base}: a conta {conta} está em responsaveis e em solicitantes; use um papel só")
    if dono and dono.lower() in {c.lower() for c in solicitantes}:
        r.erros.append(f"{base}.solicitantes: o dono do time já é responsável em todos os projetos")


def validar(dados) -> Resultado:
    r = Resultado()
    if not isinstance(dados, dict):
        r.erros.append("registro: deve ser um mapa com versao, dono_do_time, limite_paralelo e projetos")
        return r
    for chave in sorted(set(dados) - CAMPOS_RAIZ):
        r.erros.append(f"{chave}: campo desconhecido")

    if dados.get("versao") != 1:
        r.erros.append("versao: use 1")

    dono = dados.get("dono_do_time")
    if dono is None:
        r.erros.append("dono_do_time: campo obrigatório ausente")
        dono = None
    elif not isinstance(dono, str) or not CONTA.fullmatch(dono):
        r.erros.append(f"dono_do_time: conta do GitHub inválida: {dono!r}")
        dono = None

    limite = dados.get("limite_paralelo")
    minimo, maximo = LIMITE_PARALELO
    if limite is None:
        r.erros.append("limite_paralelo: campo obrigatório ausente")
    elif isinstance(limite, bool) or not isinstance(limite, int) or not minimo <= limite <= maximo:
        r.erros.append(f"limite_paralelo: use um inteiro de {minimo} a {maximo}")

    projetos = dados.get("projetos")
    if projetos is None:
        r.erros.append("projetos: campo obrigatório ausente (use [] se ainda não houver projetos)")
    elif not isinstance(projetos, list):
        r.erros.append("projetos: deve ser uma lista")
    else:
        vistos = {"id": set(), "repositorio": set()}
        for n, projeto in enumerate(projetos):
            _validar_projeto(projeto, n, dono, r, vistos)
    return r


def main(argv: list[str]) -> int:
    caminho = Path(argv[1]) if len(argv) > 1 else Path("projetos/registro.yaml")
    try:
        dados = ler_registro(caminho.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"ERRO {caminho}: arquivo não encontrado")
        return 1
    except ErroDeLeitura as erro:
        print(f"ERRO {caminho}: {erro}")
        return 1
    r = validar(dados)
    for aviso in r.avisos:
        print(f"AVISO {aviso}")
    for erro in r.erros:
        print(f"ERRO {erro}")
    if r.valido:
        total = len(dados.get("projetos") or [])
        print(f"OK {caminho}: {total} projeto(s), limite_paralelo {dados.get('limite_paralelo')}")
        return 0
    print(f"{caminho}: {len(r.erros)} erro(s)")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
