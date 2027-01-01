"""The windows: the pieces Aurorae looks for, the borders and the buttons."""

import configparser
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from gratia import janelas, paleta
from testes.casa_temporaria import gerar_tema

POS = ["topleft", "top", "topright", "left", "center", "right",
       "bottomleft", "bottom", "bottomright"]
BOTOES = ["minimize", "maximize", "restore", "close"]
ESTADOS = ["active", "inactive", "hover", "pressed", "deactivated",
           "hover-inactive", "pressed-inactive", "deactivated-inactive"]
SVG = "{http://www.w3.org/2000/svg}"


class TesteJanelas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tons = paleta.carregar()
        cls.pasta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.pasta.cleanup)
        cls.tema = janelas.gerar(cls.tons, Path(cls.pasta.name))

    def ids(self, nome):
        raiz = ET.parse(self.tema / nome).getroot()
        return {e.get("id"): e for e in raiz.iter() if e.get("id")}

    def pinturas(self, elemento):
        return {e.get(a) for e in elemento.iter()
                for a in ("fill", "stroke", "stop-color") if e.get(a)}

    def cor(self, nome):
        return f"#{self.tons[nome]}"

    def rc(self):
        leitor = configparser.ConfigParser()
        leitor.optionxform = str
        leitor.read(self.tema / "GratiaPlenarc", encoding="utf-8")
        return leitor

    def test_arquivos_do_tema(self):
        self.assertEqual(self.tema, Path(self.pasta.name) / "aurorae" / "themes" / "GratiaPlena")
        self.assertEqual(
            sorted(a.name for a in self.tema.iterdir()),
            ["GratiaPlenarc", "close.svg", "decoration.svg", "maximize.svg",
             "metadata.desktop", "minimize.svg", "restore.svg"])
        self.assertIn("Name=Gratia Plena\n",
                      (self.tema / "metadata.desktop").read_text(encoding="utf-8"))

    def test_quadros_ativo_e_inativo(self):
        ids = self.ids("decoration.svg")
        for prefixo in ("decoration", "decoration-inactive"):
            for pos in POS:
                self.assertIn(f"{prefixo}-{pos}", ids)

    def test_maximizada_so_a_barra(self):
        ids = self.ids("decoration.svg")
        for prefixo in ("decoration-maximized", "decoration-maximized-inactive"):
            with self.subTest(prefixo=prefixo):
                self.assertEqual([i for i in ids if re.fullmatch(
                    f"{prefixo}-({'|'.join(POS)})", i)], [f"{prefixo}-center"])
                self.assertEqual(self.pinturas(ids[f"{prefixo}-center"]),
                                 {self.cor("obsidian")})
                self.assertIsNone(ids[f"{prefixo}-center"].get("rx"))

    def test_borda_ativa_royal_inativa_noite(self):
        ids = self.ids("decoration.svg")
        for prefixo, borda, outra in (
                ("decoration", "royal", "noite"),
                ("decoration-inactive", "noite", "royal")):
            for pos in POS:
                if pos == "center":
                    continue
                with self.subTest(prefixo=prefixo, pos=pos):
                    pinturas = self.pinturas(ids[f"{prefixo}-{pos}"])
                    self.assertIn(self.cor(borda), pinturas)
                    self.assertNotIn(self.cor(outra), pinturas)
            self.assertEqual(self.pinturas(ids[f"{prefixo}-center"]), {self.cor("obsidian")})

    def test_sombra_em_void_dentro_do_respiro(self):
        raiz = ET.parse(self.tema / "decoration.svg").getroot()
        paradas = list(raiz.iter(f"{SVG}stop"))
        self.assertEqual({s.get("stop-color") for s in paradas}, {self.cor("void")})
        for gradiente in raiz:
            if gradiente.tag.endswith("Gradient"):
                opacidades = [float(s.get("stop-opacity")) for s in gradiente]
                self.assertEqual(opacidades, sorted(opacidades, reverse=True))
                self.assertEqual(opacidades[-1], 0)
        # the left border starts where the 24 px of shadow end
        esquerda = self.ids("decoration.svg")["decoration-left"]
        sombra, borda = list(esquerda)[:2]
        self.assertEqual(sombra.get("width"), "24")
        self.assertEqual(float(borda.get("x")) - float(sombra.get("x")), 24)

    def test_botoes_tem_estados(self):
        for botao in BOTOES:
            ids = self.ids(f"{botao}.svg")
            for estado in ESTADOS:
                with self.subTest(botao=botao, estado=estado):
                    peca = ids[f"{estado}-center"]
                    # Aurorae stretches the piece's box to the button's size
                    caixa = peca[0]
                    self.assertEqual((caixa.get("width"), caixa.get("height"),
                                      caixa.get("fill-opacity")), ("16", "16", "0"))
                    tracos = [e.get("stroke-width") for e in peca.iter() if e.get("stroke")]
                    self.assertTrue(tracos)
                    self.assertEqual(set(tracos), {"1.2"})
            self.assertIn(self.cor("silver"), self.pinturas(ids["active-center"]))

    def test_fechar_fica_rubi_ao_passar(self):
        ids = self.ids("close.svg")
        self.assertIn(self.cor("rubi"), self.pinturas(ids["hover-center"]))
        self.assertIn(self.cor("rubi"), self.pinturas(ids["hover-inactive-center"]))
        self.assertNotIn(self.cor("rubi"), self.pinturas(ids["active-center"]))

    def test_rc(self):
        rc = self.rc()
        geral = dict(rc["General"])
        esperado = {
            "TitleAlignment": "Center", "Shadow": "true", "LeftButtons": "",
            "RightButtons": "IAX",
            "ActiveTextColor": ",".join(map(str, paleta.rgb(self.tons["silver"]))),
            "InactiveTextColor": ",".join(map(str, paleta.rgb(self.tons["prata_apagada"]))),
        }
        self.assertEqual({c: geral[c] for c in esperado}, esperado)
        desenho = dict(rc["Layout"])
        esperado = {
            "TitleHeight": "22", "TitleEdgeTop": "6", "TitleEdgeBottom": "6",
            "BorderLeft": "1", "BorderRight": "1", "BorderBottom": "1",
            "ButtonWidth": "16", "ButtonHeight": "16", "ButtonSpacing": "14",
            "PaddingLeft": "24", "PaddingRight": "24", "PaddingTop": "24",
            "PaddingBottom": "24",
        }
        self.assertEqual({c: desenho[c] for c in esperado}, esperado)
        for lado in ("Top", "Bottom", "Left", "Right"):
            self.assertIn(f"TitleEdge{lado}Maximized", desenho)

    def test_so_cores_da_paleta(self):
        permitidas = set(self.tons.values())
        for arquivo in self.tema.glob("*.svg"):
            with self.subTest(arquivo=arquivo.name):
                for pintura in self.pinturas(ET.parse(arquivo).getroot()):
                    if pintura != "none" and not pintura.startswith("url("):
                        self.assertIn(pintura.lstrip("#"), permitidas)
        triplas = {",".join(map(str, paleta.rgb(v))) for v in permitidas}
        for chave, valor in self.rc()["General"].items():
            if chave.endswith("Color"):
                self.assertIn(valor, triplas, chave)

    def test_sem_filtros(self):
        for arquivo in self.tema.glob("*.svg"):
            tags = {e.tag for e in ET.parse(arquivo).iter()}
            for proibida in ("filter", "mask", "image"):
                self.assertNotIn(f"{SVG}{proibida}", tags, arquivo.name)


class TesteGerarJanelas(unittest.TestCase):
    def test_gerar_escreve_em_aurorae(self):
        with tempfile.TemporaryDirectory() as pasta:
            gerar_tema(pasta, cwd=pasta)
            tema = Path(pasta) / "aurorae" / "themes" / "GratiaPlena"
            self.assertTrue((tema / "decoration.svg").is_file())


if __name__ == "__main__":
    unittest.main()
