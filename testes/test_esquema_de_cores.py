"""The color scheme: what comes from the palette, and whether you can read the text."""

import configparser
import tempfile
import unittest
from pathlib import Path

from gratia import esquema_de_cores, paleta
from gratia.paleta import contraste
from testes.casa_temporaria import gerar_tema

BREEZE = Path("/usr/share/color-schemes/BreezeDark.colors")

PARES = {"Window": "obsidian", "View": "void", "Button": "noite",
         "Tooltip": "marinho", "Header": "obsidian", "Complementary": "void"}
GRUPOS = [*PARES, "Header][Inactive", "Selection"]


def ler(caminho):
    ini = configparser.ConfigParser(interpolation=None)
    ini.optionxform = str
    ini.read(caminho, encoding="utf-8")
    return ini


class TestePaleta(unittest.TestCase):
    def test_cores_no_formato_rrggbb(self):
        for nome, valor in paleta.carregar().items():
            with self.subTest(nome=nome):
                self.assertRegex(valor, r"^[0-9A-F]{6}$")

    def test_rgb(self):
        self.assertEqual(paleta.rgb(paleta.carregar()["imperial"]), (40, 73, 124))

    def test_contraste_wcag(self):
        branco, preto = "FF" * 3, "00" * 3
        self.assertAlmostEqual(contraste(branco, preto), 21.0)
        self.assertAlmostEqual(contraste(preto, branco), 21.0)
        self.assertAlmostEqual(contraste(branco, branco), 1.0)


class TesteEsquema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tons = paleta.carregar()
        cls.pasta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.pasta.cleanup)
        cls.arquivo = esquema_de_cores.gerar(cls.tons, Path(cls.pasta.name) / "nova")
        cls.ini = ler(cls.arquivo)

    def cor(self, grupo, chave):
        valor = self.ini[f"Colors:{grupo}"][chave]
        return "".join(f"{int(c):02X}" for c in valor.split(","))

    def chaves(self, grupo, prefixo):
        achadas = [c for c in self.ini[f"Colors:{grupo}"] if c.startswith(prefixo)]
        self.assertTrue(achadas)
        return achadas

    def test_nome_do_arquivo(self):
        self.assertEqual(self.arquivo.name, "GratiaPlena.colors")

    def test_identificacao_do_esquema(self):
        self.assertEqual(self.ini["General"]["ColorScheme"], "GratiaPlena")
        self.assertEqual(self.ini["General"]["Name"], "Gratia Plena")
        self.assertEqual(self.ini["KDE"]["contrast"], "4")

    def test_fundos_por_grupo(self):
        for grupo, nome in PARES.items():
            self.assertEqual(self.cor(grupo, "BackgroundNormal"), self.tons[nome], grupo)
        self.assertEqual(self.cor("Selection", "BackgroundNormal"), self.tons["imperial"])

    def test_cabecalho_inativo(self):
        ativo = dict(self.ini["Colors:Header"])
        inativo = dict(self.ini["Colors:Header][Inactive"])
        self.assertEqual(self.cor("Header][Inactive", "BackgroundNormal"), self.tons["void"])
        self.assertEqual(self.cor("Header][Inactive", "BackgroundAlternate"), self.tons["obsidian"])
        for chave in ("BackgroundNormal", "BackgroundAlternate"):
            del ativo[chave], inativo[chave]
        self.assertEqual(inativo, ativo)

    def test_todo_texto_tem_contraste(self):
        for grupo in GRUPOS:
            for chave in self.chaves(grupo, "Foreground"):
                for fundo in ("BackgroundNormal", "BackgroundAlternate"):
                    with self.subTest(grupo=grupo, chave=chave, fundo=fundo):
                        self.assertGreaterEqual(
                            contraste(self.cor(grupo, chave), self.cor(grupo, fundo)), 4.5)

    def test_foco_do_teclado_visivel(self):
        for grupo in GRUPOS:
            with self.subTest(grupo=grupo):
                foco = self.cor(grupo, "DecorationFocus")
                self.assertEqual(foco, self.tons["celeste"])
                self.assertGreaterEqual(
                    contraste(foco, self.cor(grupo, "BackgroundNormal")), 3)

    def test_aviso_nao_aparece(self):
        aviso = ",".join(str(c) for c in paleta.rgb(self.tons["aviso"]))
        texto = self.arquivo.read_text(encoding="utf-8")
        self.assertNotIn(aviso, texto)
        self.assertNotIn(self.tons["aviso"], texto.upper())

    def test_mesmos_grupos_do_breeze_dark(self):
        self.assertEqual(set(self.ini.sections()), set(ler(BREEZE).sections()))

    def test_mesmas_chaves_de_cor_do_breeze_dark(self):
        breeze = ler(BREEZE)
        for secao in breeze.sections():
            if secao.startswith(("Color", "WM")):
                with self.subTest(secao=secao):
                    self.assertEqual(set(self.ini[secao]), set(breeze[secao]))

    def test_efeitos_iguais_ao_breeze_dark(self):
        breeze = ler(BREEZE)
        for secao in ("ColorEffects:Disabled", "ColorEffects:Inactive"):
            self.assertEqual(dict(self.ini[secao]), dict(breeze[secao]))

    def test_barra_de_titulo(self):
        wm = {c: "".join(f"{int(n):02X}" for n in v.split(","))
              for c, v in self.ini["WM"].items()}
        self.assertEqual(wm["activeBackground"], self.tons["obsidian"])
        self.assertEqual(wm["inactiveBackground"], self.tons["void"])
        self.assertEqual(wm["activeForeground"], self.tons["silver"])
        self.assertEqual(wm["inactiveForeground"], self.tons["prata_apagada"])


class TesteGerar(unittest.TestCase):
    def test_gerar_escreve_no_destino(self):
        with tempfile.TemporaryDirectory() as pasta:
            gerar_tema(pasta, cwd=pasta)
            self.assertTrue((Path(pasta) / "color-schemes" / "GratiaPlena.colors").is_file())


if __name__ == "__main__":
    unittest.main()
