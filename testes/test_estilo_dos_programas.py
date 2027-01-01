"""The Union style: what it's made of, and what happens on computers without Union."""

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gratia import estilo_dos_programas, sistema
from testes.test_instalar import ComCasa

LISTA = '@import "variables.css";\n@import "button.css";\n@import "check.css";\n'


class TesteEstilo(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.raiz = Path(pasta.name)
        self.breeze = self.raiz / "breeze"
        self.breeze.mkdir()

    def test_sem_union_nao_gera_nada(self):
        self.assertFalse(estilo_dos_programas.disponivel(self.breeze))
        self.assertIsNone(estilo_dos_programas.gerar(self.raiz / "saida", self.breeze))
        self.assertFalse((self.raiz / "saida").exists())

    def test_ordem_dos_arquivos(self):
        """My variables before Breeze's (the first value stays), my rules after (the last wins)."""
        (self.breeze / "style.css").write_text(LISTA)
        css = estilo_dos_programas.gerar(self.raiz / "saida", self.breeze) / "contents" / "css"
        nomes = re.findall(r'@import "([^"]+)"', (css / "style.css").read_text())
        self.assertEqual(nomes, ["variaveis.css", f"{self.breeze}/variables.css",
                                 f"{self.breeze}/button.css", f"{self.breeze}/check.css",
                                 "gratia.css"])
        for nome in nomes:
            if "/" not in nome:
                self.assertTrue((css / nome).is_file(), nome)

    def test_css_inteiro_e_sem_cor_fixa(self):
        proprias = (estilo_dos_programas.FONTE / "contents/css/variaveis.css").read_text("utf-8")
        criadas = set(re.findall(r"^\s+(--[\w-]+):", proprias, re.M))
        for arquivo in (estilo_dos_programas.FONTE / "contents/css").glob("*.css"):
            texto = re.sub(r"/\*.*?\*/", "", arquivo.read_text(encoding="utf-8"), flags=re.S)
            with self.subTest(arquivo.name):
                self.assertEqual(texto.count("{"), texto.count("}"))
                self.assertNotRegex(texto, r"#[0-9a-fA-F]{3,8}\b|rgba?\(")  # the scheme decides
                # every variable comes from here or from Breeze's public ones
                usadas = set(re.findall(r"var\((--[\w-]+)\)", texto)) - criadas
                self.assertLessEqual(usadas, {"--corner-radius", "--window-text-color",
                                              "--highlight-color", "--highlight-text-color"})

    def test_metadados(self):
        dados = json.loads((estilo_dos_programas.FONTE / "metadata.json").read_text("utf-8"))
        self.assertEqual((dados["input-type"], dados["input-version"]), ("css", 1))


class TesteInstalacao(ComCasa):
    def test_sem_union_as_configuracoes_ficam_como_estao(self):
        with mock.patch.object(estilo_dos_programas, "disponivel", return_value=False):
            self.instalar()
        self.assertFalse(any("systemsettingsrc" in c for c in self.plasma.comandos))

    def test_backup_antigo_tira_as_duas_linhas_ao_desinstalar(self):
        """Who installed before the style existed has no systemsettingsrc in the backup."""
        antiga = [a for a in sistema.ARQUIVOS if "systemsettings" not in a]
        with mock.patch.object(sistema, "ARQUIVOS", antiga):
            self.instalar()
        self.plasma.comandos.clear()
        self.desinstalar()
        tiradas = [c for c in self.plasma.comandos if "systemsettingsrc" in c]
        self.assertEqual([(c[-2], c[-1]) for c in tiradas],
                         [("widgetStyle", "--delete"), ("unionStyle", "--delete")])

    def test_backup_novo_nao_precisa(self):
        self.instalar()
        self.plasma.comandos.clear()
        self.desinstalar()
        self.assertFalse(any("--delete" in c for c in self.plasma.comandos))


if __name__ == "__main__":
    unittest.main()
