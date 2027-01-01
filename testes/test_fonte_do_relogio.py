"""The clock font: lining figures, the new name and the license."""

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gratia import fonte_do_relogio, paleta

ORIGEM = Path("/usr/share/fonts/catharsis-cormorant-garamond-fonts/CormorantGaramond-SemiBold.otf")
ALGARISMOS = range(ord("0"), ord("9") + 1)
FALTA_FONTTOOLS = importlib.util.find_spec("fontTools") is None


def substituicoes(tipo, recurso):
    """Glyph -> replacement, according to a simple substitution feature."""
    gsub = tipo["GSUB"].table
    mapa = {}
    for registro in gsub.FeatureList.FeatureRecord:
        if registro.FeatureTag == recurso:
            for indice in registro.Feature.LookupListIndex:
                for sub in gsub.LookupList.Lookup[indice].SubTable:
                    mapa.update(getattr(sub, "ExtSubTable", sub).mapping)
    return mapa


@unittest.skipIf(FALTA_FONTTOOLS, "AVISO: falta python3-fonttools")
@unittest.skipUnless(ORIGEM.is_file() and fonte_do_relogio.LICENCA.is_file(),
                     "AVISO: falta catharsis-cormorant-garamond-fonts")
class TesteFonte(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fontTools.ttLib import TTFont
        pasta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(pasta.cleanup)
        cls.destino = Path(pasta.name)
        cls.arquivo = fonte_do_relogio.gerar(ORIGEM, cls.destino)
        cls.original = TTFont(ORIGEM)
        cls.derivada = TTFont(cls.arquivo)

    def nomes(self, ident, tipo=None):
        return {r.toUnicode() for r in (tipo or self.derivada)["name"].names if r.nameID == ident}

    def test_familia_renomeada(self):
        self.assertEqual(self.arquivo, self.destino / "fonts/GratiaSerif-SemiBold.otf")
        for ident, esperado in [(1, "Gratia Serif"), (2, "SemiBold"),
                                (4, "Gratia Serif SemiBold"), (6, "GratiaSerif-SemiBold"),
                                (16, "Gratia Serif"), (17, "SemiBold")]:
            self.assertEqual(self.nomes(ident), {esperado}, f"name ID {ident}")
        for registro in self.derivada["name"].names:
            if registro.nameID not in (0, 10, 13, 14):
                self.assertNotIn("Cormorant", registro.toUnicode(), f"name ID {registro.nameID}")
        cff = self.derivada["CFF "].cff
        self.assertEqual(cff.fontNames, ["GratiaSerif-SemiBold"])
        self.assertEqual(cff.topDictIndex[0].FullName, "Gratia Serif SemiBold")
        self.assertNotIn("Cormorant", getattr(cff.topDictIndex[0], "FamilyName", ""))
        self.assertEqual(self.derivada["OS/2"].usWeightClass, 600)

    def test_fontconfig_reconhece(self):
        saida = subprocess.run(
            ["fc-scan", "-f", "%{family}|%{weight}|%{style}|%{postscriptname}", str(self.arquivo)],
            check=True, capture_output=True, text=True).stdout
        # 180 is fontconfig's "semibold"
        self.assertEqual(saida, "Gratia Serif|180|SemiBold|GratiaSerif-SemiBold")

    def test_creditos_preservados(self):
        for ident in (0, 13, 14):
            self.assertEqual(self.nomes(ident), self.nomes(ident, self.original))
        plataformas = {r.platformID for r in self.derivada["name"].names if r.nameID == 10}
        self.assertEqual(plataformas, {1, 3})
        for descricao in self.nomes(10):
            self.assertIn("Derivada da Cormorant Garamond", descricao)

    def test_algarismos_alinhados(self):
        lnum = substituicoes(self.original, "lnum")
        antes = self.original.getBestCmap()
        tabelas = [t for t in self.derivada["cmap"].tables if t.isUnicode()]
        self.assertTrue(tabelas)
        for tabela in tabelas:
            for codigo in ALGARISMOS:
                self.assertEqual(tabela.cmap[codigo], lnum[antes[codigo]])

    def test_recursos_de_algarismos(self):
        antes, depois = self.original.getBestCmap(), self.derivada.getBestCmap()
        onum = substituicoes(self.derivada, "onum")
        tnum = substituicoes(self.derivada, "tnum")
        tabulares = substituicoes(self.original, "tnum")
        for codigo in ALGARISMOS:
            # onum gives back the old default; tnum stays lining
            self.assertEqual(onum[depois[codigo]], antes[codigo])
            self.assertEqual(tnum[depois[codigo]], tabulares[depois[codigo]])
            self.assertTrue(tnum[depois[codigo]].endswith(".tf"))

    def test_mesma_altura(self):
        from fontTools.pens.boundsPen import BoundsPen
        glifos, cmap = self.derivada.getGlyphSet(), self.derivada.getBestCmap()

        def topo(letra):
            caneta = BoundsPen(glifos)
            glifos[cmap[ord(letra)]].draw(caneta)
            return caneta.bounds[3]

        em = self.derivada["head"].unitsPerEm
        self.assertLess(abs(topo("1") - topo("8")), 0.05 * em)

    def test_mesmo_arquivo_em_qualquer_dia(self):
        """Otherwise every ./install.sh would find a new font and restart the panel."""
        fontes = []
        for dia in ("1000000000", "1800000000"):  # the clock fontTools uses
            with (tempfile.TemporaryDirectory() as pasta,
                  mock.patch.dict(os.environ, SOURCE_DATE_EPOCH=dia)):
                fontes.append(fonte_do_relogio.gerar(ORIGEM, Path(pasta)).read_bytes())
        self.assertEqual(*fontes)

    def test_licenca_acompanha(self):
        copia = self.destino / "fonts/GratiaSerif-OFL.txt"
        self.assertEqual(copia.read_bytes(), fonte_do_relogio.LICENCA.read_bytes())


class TesteLocalizar(unittest.TestCase):
    def test_aceita_a_cormorant_garamond_semibold(self):
        resposta = f"Cormorant Garamond,Cormorant Garamond SemiBold\n180\n{ORIGEM}"
        self.assertEqual(fonte_do_relogio.localizar(lambda comando: resposta), ORIGEM)

    def test_recusa_substituta(self):
        for resposta in ["Noto Sans,Noto Sans SemiBold\n180\n/x/NotoSans.ttf",
                         "Cormorant Infant\n180\n/x/CormorantInfant.otf",
                         "Cormorant Garamond\n80\n/x/CormorantGaramond-Regular.otf",
                         ""]:
            with self.subTest(resposta=resposta):
                with self.assertRaisesRegex(fonte_do_relogio.FonteAusente,
                                            "catharsis-cormorant-garamond-fonts"):
                    fonte_do_relogio.localizar(lambda comando: resposta)


class TesteGerarSemDependencia(unittest.TestCase):
    """gerar.py finishes the other generators, says what's missing and exits with an error."""

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)

    def rodar(self, **ambiente):
        destino = self.pasta / "build"
        processo = subprocess.run(
            [sys.executable, "-B", str(paleta.RAIZ / "gerar.py"), str(destino)],
            env=os.environ | ambiente, capture_output=True, text=True)
        self.assertEqual(processo.returncode, 1, processo.stderr)
        self.assertNotIn("Traceback", processo.stderr)
        self.assertTrue((destino / "color-schemes").is_dir())
        self.assertTrue((destino / "barra.js").is_file())
        self.assertFalse((destino / "fonts").exists())
        return processo.stderr

    def test_sem_a_fonte(self):
        falso = self.pasta / "fc-match"
        falso.write_text("#!/bin/sh\nprintf 'Noto Sans\\n180\\n/x/NotoSans.ttf'\n")
        falso.chmod(0o755)
        erro = self.rodar(PATH=f"{self.pasta}{os.pathsep}{os.environ['PATH']}")
        self.assertIn("catharsis-cormorant-garamond-fonts", erro)

    @unittest.skipUnless(ORIGEM.is_file(), "AVISO: falta catharsis-cormorant-garamond-fonts")
    def test_sem_fonttools(self):
        (self.pasta / "fontTools.py").write_text("raise ImportError('simulado')\n")
        erro = self.rodar(PYTHONPATH=str(self.pasta))
        self.assertIn("python3-fonttools", erro)


if __name__ == "__main__":
    unittest.main()
