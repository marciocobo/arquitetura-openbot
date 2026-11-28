"""Testes do scripts/validar-registro.py.

Rodar a partir da raiz do repositório:
    python3 -m unittest discover -s scripts/testes -v
"""

import importlib.util
import io
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("validar_registro", RAIZ / "scripts" / "validar-registro.py")
vr = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = vr  # dataclasses precisa do módulo registrado
_spec.loader.exec_module(vr)

VALIDO = textwrap.dedent(
    """\
    versao: 1
    dono_do_time: marciocobo
    limite_paralelo: 2
    projetos:
      - id: app-entregas   # comentário no fim da linha
        repositorio: exemplo/app-entregas
        plataformas: [android, ios, backend]
        stack:
          mobile: kmp-compose
          backend: ktor
        adr: null
        banco: postgresql
        verificacao:
          android: ./gradlew :androidApp:testDebugUnitTest
          ios: "xcodebuild test -scheme iosApp # não é comentário"
          backend: ./gradlew :server:test
        publica_em_producao: false
        situacao: em-adaptacao
        responsaveis: [ana-exemplo]
        solicitantes:
          - carla-exemplo
          - bruno-exemplo
      - id: portal-clientes
        repositorio: exemplo/portal-clientes
        plataformas: [web]
        verificacao:
          web: npm test
        publica_em_producao: true
        situacao: ativo
        responsaveis: [fabio-exemplo]
        solicitantes: []
    """
)


def _validar(texto: str) -> "vr.Resultado":
    return vr.validar(vr.ler_registro(texto))


def _trocar(texto: str, antigo: str, novo: str) -> str:
    assert antigo in texto, antigo
    return texto.replace(antigo, novo, 1)


class LeituraTest(unittest.TestCase):
    def test_le_estrutura_e_valores(self):
        dados = vr.ler_registro(VALIDO)
        p = dados["projetos"][0]
        self.assertEqual(dados["limite_paralelo"], 2)
        self.assertEqual(p["plataformas"], ["android", "ios", "backend"])
        self.assertIsNone(p["adr"])
        self.assertIs(p["publica_em_producao"], False)
        self.assertEqual(p["solicitantes"], ["carla-exemplo", "bruno-exemplo"])
        self.assertEqual(p["verificacao"]["ios"], "xcodebuild test -scheme iosApp # não é comentário")
        self.assertEqual(dados["projetos"][1]["solicitantes"], [])

    def test_registro_do_repositorio_e_valido(self):
        r = vr.validar(vr.ler_registro((RAIZ / "projetos" / "registro.yaml").read_text(encoding="utf-8")))
        self.assertEqual(r.erros, [])

    def test_lista_no_mesmo_recuo_da_chave(self):
        dados = vr.ler_registro("lista:\n- a\n- b\noutra: 1\n")
        self.assertEqual(dados, {"lista": ["a", "b"], "outra": 1})

    def test_recusa_tabulacao(self):
        with self.assertRaisesRegex(vr.ErroDeLeitura, "linha 2: use espaços"):
            vr.ler_registro("projetos:\n\t- a\n")

    def test_recusa_chave_repetida(self):
        with self.assertRaisesRegex(vr.ErroDeLeitura, "linha 2: chave repetida: versao"):
            vr.ler_registro("versao: 1\nversao: 2\n")

    def test_recusa_bloco_multilinha(self):
        with self.assertRaisesRegex(vr.ErroDeLeitura, "não aceita"):
            vr.ler_registro("nota: |\n  texto\n")

    def test_recusa_indentacao_inesperada(self):
        with self.assertRaisesRegex(vr.ErroDeLeitura, "linha 2: indentação inesperada"):
            vr.ler_registro("versao: 1\n   solto: 2\n")


class RegistroValidoTest(unittest.TestCase):
    def test_registro_valido_sem_erros(self):
        r = _validar(VALIDO)
        self.assertEqual(r.erros, [])
        self.assertTrue(r.valido)

    def test_stack_mobile_omitida_vira_aviso(self):
        texto = _trocar(VALIDO, "      mobile: kmp-compose\n", "")
        r = _validar(texto)
        self.assertEqual(r.erros, [])
        self.assertIn("projetos[0] (app-entregas).stack.mobile: não informado; o time assume kmp-compose", r.avisos)


class CadastroIncompletoTest(unittest.TestCase):
    """Tarefa 2.2: item incompleto indica o campo que falta (spec registro-projetos)."""

    def test_sem_repositorio(self):
        r = _validar(_trocar(VALIDO, "    repositorio: exemplo/app-entregas\n", ""))
        self.assertIn("projetos[0] (app-entregas).repositorio: campo obrigatório ausente", r.erros)
        self.assertFalse(r.valido)

    def test_sem_plataformas(self):
        r = _validar(_trocar(VALIDO, "plataformas: [android, ios, backend]", "plataformas: []"))
        self.assertIn("projetos[0] (app-entregas).plataformas: campo obrigatório ausente", r.erros)

    def test_campo_desconhecido(self):
        r = _validar(_trocar(VALIDO, "    situacao: ativo\n", "    situacao: ativo\n    situcao: ativo\n"))
        self.assertTrue(any("campo desconhecido" in e for e in r.erros), r.erros)

    def test_comando_de_verificacao_faltando(self):
        r = _validar(_trocar(VALIDO, "      backend: ./gradlew :server:test\n", ""))
        self.assertIn("projetos[0] (app-entregas).verificacao.backend: comando ausente", r.erros)

    def test_stack_fora_do_padrao_sem_adr(self):
        r = _validar(_trocar(VALIDO, "      mobile: kmp-compose", "      mobile: flutter"))
        self.assertIn(
            "projetos[0] (app-entregas).adr: obrigatório para stack fora do padrão (mobile=flutter)", r.erros
        )
        r = _validar(_trocar(_trocar(VALIDO, "      mobile: kmp-compose", "      mobile: flutter"),
                             "adr: null", "adr: docs/adr/0001-flutter.md"))
        self.assertEqual(r.erros, [])

    def test_banco_diferente_de_postgresql(self):
        r = _validar(_trocar(VALIDO, "banco: postgresql", "banco: mysql"))
        self.assertTrue(any(e.endswith("outro banco é decisão do dono do time") for e in r.erros), r.erros)

    def test_repositorio_repetido(self):
        r = _validar(_trocar(VALIDO, "exemplo/portal-clientes", "exemplo/app-entregas"))
        self.assertIn(
            "projetos[1] (portal-clientes).repositorio: repositório já cadastrado em outro projeto", r.erros
        )


class LimiteParaleloTest(unittest.TestCase):
    """Tarefa 2.2.1: inteiro de 1 a 6."""

    def test_valores_validos(self):
        for valor in (1, 2, 6):
            with self.subTest(valor=valor):
                self.assertEqual(_validar(_trocar(VALIDO, "limite_paralelo: 2", f"limite_paralelo: {valor}")).erros, [])

    def test_valores_invalidos(self):
        for valor in ("0", "7", "-1", "dois", "true", "2.5"):
            with self.subTest(valor=valor):
                r = _validar(_trocar(VALIDO, "limite_paralelo: 2", f"limite_paralelo: {valor}"))
                self.assertIn("limite_paralelo: use um inteiro de 1 a 6", r.erros)

    def test_ausente(self):
        r = _validar(_trocar(VALIDO, "limite_paralelo: 2\n", ""))
        self.assertIn("limite_paralelo: campo obrigatório ausente", r.erros)


class PapeisTest(unittest.TestCase):
    """Tarefa 2.2.2: dono do time, responsáveis e solicitantes."""

    def test_conta_nos_dois_papeis(self):
        r = _validar(_trocar(VALIDO, "responsaveis: [ana-exemplo]", "responsaveis: [ana-exemplo, Carla-Exemplo]"))
        self.assertIn(
            "projetos[0] (app-entregas): a conta carla-exemplo está em responsaveis e em solicitantes; use um papel só",
            r.erros,
        )

    def test_projeto_sem_responsavel_e_aviso(self):
        # Spec pessoas-permissoes: sem responsável, o dono do time é o único responsável.
        r = _validar(_trocar(VALIDO, "responsaveis: [ana-exemplo]", "responsaveis: []"))
        self.assertEqual(r.erros, [])
        self.assertIn("projetos[0] (app-entregas).responsaveis: vazio; o dono do time é o único responsável", r.avisos)

    def test_dono_como_solicitante(self):
        r = _validar(_trocar(VALIDO, "solicitantes: []", "solicitantes: [marciocobo]"))
        self.assertIn(
            "projetos[1] (portal-clientes).solicitantes: o dono do time já é responsável em todos os projetos", r.erros
        )

    def test_conta_invalida_e_repetida(self):
        r = _validar(_trocar(VALIDO, "responsaveis: [fabio-exemplo]", "responsaveis: [fabio-exemplo, fabio-exemplo, -x]"))
        self.assertIn("projetos[1] (portal-clientes).responsaveis: conta repetida: fabio-exemplo", r.erros)
        self.assertIn("projetos[1] (portal-clientes).responsaveis[2]: conta do GitHub inválida: '-x'", r.erros)

    def test_sem_dono_do_time(self):
        r = _validar(_trocar(VALIDO, "dono_do_time: marciocobo\n", ""))
        self.assertIn("dono_do_time: campo obrigatório ausente", r.erros)


class LinhaDeComandoTest(unittest.TestCase):
    def _rodar(self, texto: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "registro.yaml"
            caminho.write_text(texto, encoding="utf-8")
            saida = io.StringIO()
            with redirect_stdout(saida):
                codigo = vr.main(["validar-registro.py", str(caminho)])
        return codigo, saida.getvalue()

    def test_valido_sai_com_zero(self):
        codigo, saida = self._rodar(VALIDO)
        self.assertEqual(codigo, 0)
        self.assertIn("OK", saida)

    def test_invalido_sai_com_um(self):
        codigo, saida = self._rodar(_trocar(VALIDO, "limite_paralelo: 2", "limite_paralelo: 9"))
        self.assertEqual(codigo, 1)
        self.assertIn("ERRO limite_paralelo", saida)

    def test_erro_de_leitura_sai_com_um(self):
        codigo, saida = self._rodar("versao: 1\nversao: 1\n")
        self.assertEqual(codigo, 1)
        self.assertIn("linha 2: chave repetida", saida)


if __name__ == "__main__":
    unittest.main()
