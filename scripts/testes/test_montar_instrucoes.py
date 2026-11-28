"""Testes do scripts/montar-instrucoes.py e conferência dos arquivos de agentes/.

Rodar a partir da raiz do repositório:
    python3 -m unittest discover -s scripts/testes -v
"""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("montar_instrucoes", RAIZ / "scripts" / "montar-instrucoes.py")
mi = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = mi
_spec.loader.exec_module(mi)

PAPEL = "# X\n\n## Instruções\n\n```text\nPAPEL: X\nregra\n```\n\n## Rastreabilidade\n\n| a | b |\n"
COMUNS = "# Comuns\n\n## Instruções\n\n```text\nREGRAS COMUNS\n```\n"


class MontagemTest(unittest.TestCase):
    def _pasta(self, arquivos: dict) -> Path:
        pasta = Path(tempfile.mkdtemp())
        for nome, texto in arquivos.items():
            (pasta / f"{nome}.md").write_text(texto, encoding="utf-8")
        return pasta

    def test_junta_comuns_e_papel(self):
        pasta = self._pasta({"_regras-comuns": COMUNS, "x": PAPEL})
        self.assertEqual(mi.montar("x", pasta), "REGRAS COMUNS\n\nPAPEL: X\nregra\n")

    def test_ignora_blocos_fora_da_secao(self):
        texto = PAPEL + "\n## Exemplo\n\n```text\nnão entra\n```\n"
        pasta = self._pasta({"_regras-comuns": COMUNS, "x": texto})
        self.assertNotIn("não entra", mi.montar("x", pasta))

    def test_titulo_dentro_do_bloco_nao_encerra_a_secao(self):
        texto = "# X\n\n## Instruções\n\n```text\nFORMATO\n## Plano v1\nfim\n```\n\n## Outra\n"
        pasta = self._pasta({"_regras-comuns": COMUNS, "x": texto})
        self.assertTrue(mi.montar("x", pasta).endswith("FORMATO\n## Plano v1\nfim\n"))

    def test_recusa_sem_secao(self):
        pasta = self._pasta({"_regras-comuns": COMUNS, "x": "# X\n\n```text\na\n```\n"})
        with self.assertRaisesRegex(mi.ErroDeMontagem, "Instruções' não encontrada"):
            mi.montar("x", pasta)

    def test_recusa_dois_blocos(self):
        texto = "# X\n\n## Instruções\n\n```text\na\n```\n\n```text\nb\n```\n"
        pasta = self._pasta({"_regras-comuns": COMUNS, "x": texto})
        with self.assertRaisesRegex(mi.ErroDeMontagem, "exatamente um bloco"):
            mi.montar("x", pasta)

    def test_recusa_acima_do_limite(self):
        texto = "# X\n\n## Instruções\n\n```text\n" + "a" * mi.LIMITE_OPENBOT + "\n```\n"
        pasta = self._pasta({"_regras-comuns": COMUNS, "x": texto})
        with self.assertRaisesRegex(mi.ErroDeMontagem, "acima do limite"):
            mi.montar("x", pasta)

    def test_papel_inexistente(self):
        pasta = self._pasta({"_regras-comuns": COMUNS})
        with self.assertRaisesRegex(mi.ErroDeMontagem, "não encontrado"):
            mi.montar("y", pasta)


class AgentesDoRepositorioTest(unittest.TestCase):
    """Os oito papéis do time montam sem erro e dentro do limite."""

    def test_todos_os_papeis(self):
        for papel in mi.PAPEIS:
            with self.subTest(papel=papel):
                texto = mi.montar(papel)
                self.assertTrue(texto.startswith("REGRAS COMUNS DO TIME DE AGENTES"))
                self.assertIn("PAPEL: ", texto)
                self.assertLess(len(texto), mi.LIMITE_OPENBOT)

    def test_papeis_existem_e_nada_sobra(self):
        arquivos = {p.stem for p in (RAIZ / "agentes").glob("*.md")} - {"_regras-comuns"}
        self.assertEqual(arquivos, set(mi.PAPEIS))

    def test_contrato_de_saida_nos_comuns(self):
        comuns = mi.ler("_regras-comuns")
        for campo in ("situacao:", "repositorio:", "issue:", "branch:", "commit:", "resumo:", "pendencias:"):
            self.assertIn(campo, comuns)

    def test_qa_tem_campos_extras_da_spec(self):
        qa = mi.ler("qa")
        for campo in ("qa_nota", "comparacao_spec", "testes_visuais", "regressivo", "ci_cobertura", "executado", "sem_teste"):
            self.assertIn(campo, qa)


if __name__ == "__main__":
    unittest.main()
