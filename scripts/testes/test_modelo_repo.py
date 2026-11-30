"""Conferência do modelo de repositório de projeto (modelos/repo-projeto/).

Rodar a partir da raiz do repositório:
    python3 -m unittest discover -s scripts/testes -v
"""

import json
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
MODELO = RAIZ / "modelos" / "repo-projeto"

# Rótulos do design D9.
D9 = (
    ["spec", "plano-aprovado", "bug", "fix", "feature", "conectar-repo", "adaptacao", "projeto-ativo"]
    + [f"area:{a}" for a in ("ux", "android", "ios", "web", "backend", "arquitetura")]
    + [
        f"estado:{e}"
        for e in (
            "triagem", "aguardando-usuario", "aguardando-aprovacao", "na-fila", "aguardando-dependencia",
            "em-andamento", "qa", "pr-aberto", "bloqueado", "concluido",
        )
    ]
    + ["prioridade:alta", "prioridade:normal"]
)


class RotulosTest(unittest.TestCase):
    def setUp(self):
        self.rotulos = json.loads((MODELO / "labels.json").read_text(encoding="utf-8"))["rotulos"]

    def test_exatamente_os_rotulos_de_d9(self):
        nomes = [r["name"] for r in self.rotulos]
        self.assertEqual(len(nomes), len(set(nomes)), "rótulo repetido")
        self.assertEqual(sorted(nomes), sorted(D9))

    def test_formato_aceito_pelo_github(self):
        for r in self.rotulos:
            with self.subTest(rotulo=r["name"]):
                self.assertRegex(r["color"], r"^[0-9a-f]{6}$")
                self.assertLessEqual(len(r["description"]), 100)
                self.assertLessEqual(len(r["name"]), 50)
                self.assertNotIn("\t", r["description"])


class ModelosDeIssueTest(unittest.TestCase):
    """Sem PyYAML: confere as linhas que importam para o fluxo."""

    ESPERADO = {"spec.yml": "spec", "bug.yml": "bug", "fix.yml": "fix"}

    def test_cada_modelo_aplica_seu_rotulo(self):
        nomes = {r["name"] for r in json.loads((MODELO / "labels.json").read_text(encoding="utf-8"))["rotulos"]}
        for arquivo, rotulo in self.ESPERADO.items():
            with self.subTest(arquivo=arquivo):
                texto = (MODELO / ".github" / "ISSUE_TEMPLATE" / arquivo).read_text(encoding="utf-8")
                linha = re.search(r"^labels: \[(.*)\]$", texto, flags=re.M)
                self.assertIsNotNone(linha)
                self.assertEqual(linha.group(1), f'"{rotulo}"')
                self.assertIn(rotulo, nomes)

    def test_campos_que_a_triagem_exige_sao_obrigatorios(self):
        # Triagem do Orquestrador: spec precisa de objetivo e critérios; bug de passos, esperado e obtido.
        exigidos = {"spec.yml": ["objetivo", "criterios"], "bug.yml": ["passos", "esperado", "obtido"],
                    "fix.yml": ["o-que-corrigir", "como-verificar"]}
        for arquivo, ids in exigidos.items():
            texto = (MODELO / ".github" / "ISSUE_TEMPLATE" / arquivo).read_text(encoding="utf-8")
            blocos = re.split(r"^  - type: ", texto, flags=re.M)
            for campo in ids:
                with self.subTest(arquivo=arquivo, campo=campo):
                    bloco = next(b for b in blocos if re.search(rf"^    id: {campo}$", b, flags=re.M))
                    self.assertIn("required: true", bloco)


class CiDoModeloTest(unittest.TestCase):
    """Sem PyYAML: confere a estrutura que as specs exigem do ci.yml do modelo."""

    def setUp(self):
        self.ci = (MODELO / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")

    def test_arquivos_do_modelo(self):
        for arquivo in ("AGENTS.md", "config/cobertura-exclusoes.txt", "scripts/resumo-cobertura.py", "scripts/cobertura-ios.py"):
            with self.subTest(arquivo=arquivo):
                self.assertTrue((MODELO / arquivo).is_file())

    def test_quatro_jobs_por_caminho(self):
        for job in ("android", "ios", "web", "backend"):
            with self.subTest(job=job):
                self.assertRegex(self.ci, rf"(?m)^  {job}:$")
                self.assertIn(f"needs.mudancas.outputs.{job if job != 'android' else 'kotlin'} == 'true'", self.ci)

    def test_ios_em_macos_e_postgres_no_backend(self):
        self.assertIn("runs-on: macos-latest", self.ci)
        self.assertRegex(self.ci, r"image: postgres:\d+")

    def test_main_nao_cancela_execucao_anterior(self):
        # Merges seguidos não podem cancelar o CI do commit anterior da main (QA pós-merge).
        self.assertIn("cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}", self.ci)

    def test_main_nunca_grava_referencias(self):
        # O squash pode levar "[gravar-referencias]" para a main; lá o CI sempre compara.
        self.assertIn("GRAVAR: ${{ github.ref != 'refs/heads/main' && contains(", self.ci)

    def test_sem_segredos_nem_producao_no_ci(self):
        self.assertNotIn("secrets.", self.ci)
        self.assertNotIn("environment:", self.ci)
        self.assertIn("contents: read", self.ci)

    def test_job_final_exigido_pela_main(self):
        # Nome usado como check exigido no ruleset (docs/novo-projeto.md, passo 2).
        self.assertIn("name: CI concluído", self.ci)
        self.assertIn("needs: [mudancas, android, ios, web, backend]", self.ci)

    def test_exclusoes_do_modelo_vazias(self):
        linhas = (MODELO / "config" / "cobertura-exclusoes.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual([l for l in linhas if l.strip() and not l.startswith("#")], [])


if __name__ == "__main__":
    unittest.main()
