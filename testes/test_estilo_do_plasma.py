"""The Plasma style: the glass, the pieces of each frame and the text's contrast."""

import json
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from gratia import esquema_de_cores, tema_global, paleta, estilo_do_plasma
from testes.casa_temporaria import gerar_tema

POS = ["topleft", "top", "topright", "left", "center", "right",
       "bottomleft", "bottom", "bottomright"]
LADOS = ["top", "bottom", "left", "right"]
ESTADOS = ["normal", "hover", "focus", "minimized", "attention", "progress",
           "focus-hover"]
QUADROS = ["widgets/panel-background.svg", "dialogs/background.svg",
           "widgets/tooltip.svg"]
# The ones Plasma uses while KWin's blur is working.
VIDROS = [f"translucent/{nome}" for nome in QUADROS]
SVG = "{http://www.w3.org/2000/svg}"


class TesteEstilo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tons = paleta.carregar()
        cls.pasta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.pasta.cleanup)
        cls.tema = estilo_do_plasma.gerar(cls.tons, Path(cls.pasta.name))

    def svg(self, nome):
        return ET.parse(self.tema / nome).getroot()

    def ids(self, nome):
        return {e.get("id"): e for e in self.svg(nome).iter() if e.get("id")}

    def tamanho(self, elemento):
        return float(elemento.get("width")), float(elemento.get("height"))

    def test_pasta_do_tema(self):
        self.assertEqual(self.tema, Path(self.pasta.name) / "desktoptheme" / "gratiaplena")

    def test_quadros_completos(self):
        for nome in QUADROS + VIDROS:
            ids = self.ids(nome)
            for pos in POS:
                with self.subTest(nome=nome, pos=pos):
                    self.assertIn(pos, ids)
            for lado in LADOS:
                with self.subTest(nome=nome, lado=lado):
                    self.assertIn(f"hint-{lado}-margin", ids)

    def test_margens_da_barra_comportam_icone_de_34(self):
        ids = self.ids("widgets/panel-background.svg")
        for prefixo in ("", "thick-"):
            with self.subTest(prefixo=prefixo):
                alto = self.tamanho(ids[f"{prefixo}hint-top-margin"])[1]
                baixo = self.tamanho(ids[f"{prefixo}hint-bottom-margin"])[1]
                self.assertGreaterEqual(48 - alto - baixo, 34)
        self.assertIn("thick-center", ids)

    def test_filete_em_volta_da_barra(self):
        ids = self.ids("widgets/panel-background.svg")
        for lado in LADOS:
            with self.subTest(lado=lado):
                filete = [e for e in ids[lado] if e.get("fill") == f"#{self.tons['silver']}"]
                menor = min(self.tamanho(filete[0]))
                self.assertEqual((len(filete), menor, filete[0].get("fill-opacity")),
                                 (1, 1, "0.25"))

    def test_barra_tem_cantos_redondos(self):
        ids = self.ids("widgets/panel-background.svg")
        for pos in ("topleft", "topright", "bottomleft", "bottomright"):
            with self.subTest(pos=pos):
                self.assertTrue(all("A 1" in e.get("d") for e in ids[pos]))

    def test_sombras_em_void(self):
        for nome in QUADROS + VIDROS:
            ids = self.ids(nome)
            for pos in POS:
                self.assertIn(f"shadow-{pos}", ids, nome)
                self.assertIn(f"mask-{pos}", ids, nome)
            for lado in LADOS:
                dica = self.tamanho(ids[f"shadow-hint-{lado}-margin"])
                esperada = estilo_do_plasma.SOMBRA if "panel" in nome else estilo_do_plasma.SOMBRA_POPUP
                self.assertEqual(dica, (esperada, esperada), nome)
            paradas = list(self.svg(nome).iter(f"{SVG}stop"))
            self.assertEqual({s.get("stop-color") for s in paradas}, {f"#{self.tons['void']}"})

    def test_sombra_acompanha_a_curva_dos_cantos(self):
        """Over white, a shadow that stopped at the square left a bright triangle on each corner."""
        for nome in QUADROS + VIDROS:
            ids = self.ids(nome)
            raio = self.tamanho(list(ids["mask-topleft"])[0])[0]
            s = self.tamanho(ids["shadow-hint-top-margin"])[0]
            for pos in ("topleft", "topright", "bottomleft", "bottomright"):
                with self.subTest(nome=nome, pos=pos):
                    self.assertEqual(self.tamanho(ids[f"shadow-{pos}"]), (s + raio, s + raio))

    def test_desfoque_nao_passa_da_moldura(self):
        for nome in VIDROS:
            ids = self.ids(nome)
            for pos in POS:
                with self.subTest(nome=nome, pos=pos):
                    caixa, forma = list(ids[f"mask-{pos}"])
                    self.assertEqual(caixa.get("fill-opacity"), "0")
                    if forma.get("width"):
                        folga = [a - b for a, b in zip(self.tamanho(caixa), self.tamanho(forma))]
                        self.assertEqual(sorted(folga), [0, 0] if pos == "center" else [0, 1])

    def test_sem_desfoque_tudo_e_opaco(self):
        """Plasma 6.8 only looks in translucent/, and only with the blur on."""
        for nome in QUADROS:
            with self.subTest(nome=nome):
                opaco = (self.tema / nome).read_text(encoding="utf-8")
                vidro = (self.tema / "translucent" / nome).read_text(encoding="utf-8")
                self.assertNotEqual(opaco, vidro)
                for opacidade in {estilo_do_plasma.OPACIDADE_BARRA, estilo_do_plasma.OPACIDADE_POPUP}:
                    vidro = vidro.replace(f' fill-opacity="{opacidade}"', "")
                self.assertEqual(opaco, vidro)
                if nome != "dialogs/background.svg":  # this one is the menu's
                    solido = (self.tema / "solid" / nome).read_text(encoding="utf-8")
                    self.assertEqual(solido, opaco)

    def test_fundo_do_menu(self):
        """Only the menu's, and less see-through than the popups'."""
        centro = self.ids("solid/dialogs/background.svg")["center"]
        self.assertEqual(centro.get("fill-opacity"), str(estilo_do_plasma.OPACIDADE_MENU))
        self.assertGreater(estilo_do_plasma.OPACIDADE_MENU, estilo_do_plasma.OPACIDADE_POPUP)

    def test_controles_completos(self):
        """The names Plasma looks for in each piece. Miss one and it vanishes."""
        esperados = {
            "viewitem": ["normal", "hover", "selected", "selected+hover"],
            "listitem": ["normal", "hover", "pressed", "section"],
            "button": ["normal", "hover", "focus", "pressed", "shadow", "mask-normal",
                       "toolbutton-hover", "toolbutton-focus", "toolbutton-pressed"],
            "lineedit": ["base", "hover", "focus"],
            "tabbar": [f"{lado}-active-tab" for lado in ("north", "south", "east", "west")],
            "slider": ["groove", "groove-highlight"],
            "scrollbar": ["background-horizontal", "background-vertical", "slider",
                          "mouseover-slider"],
            "bar_meter_horizontal": ["bar-active", "bar-inactive"],
            "plasmoidheading": ["header", "footer"],
            "frame": ["plain", "raised", "sunken"],
        }
        for nome, prefixos in esperados.items():
            ids = self.ids(f"widgets/{nome}.svg")
            for prefixo in prefixos:
                for pos in POS:
                    self.assertIn(f"{prefixo}-{pos}", ids, nome)
        soltos = {"switch": ["hint-bar-size", "handle", "handle-hover", "handle-focus",
                             "handle-pressed", "handle-shadow",
                             *(f"{e}-{p}" for e in ("active", "inactive")
                               for p in ("left", "center", "right"))],
                  "slider": ["hint-handle-size", *(f"{e}-slider-{p}"
                             for e in ("horizontal", "vertical")
                             for p in ("handle", "hover", "focus", "shadow"))],
                  "line": ["horizontal-line", "vertical-line"]}
        for nome, pecas in soltos.items():
            self.assertLessEqual(set(pecas), set(self.ids(f"widgets/{nome}.svg")), nome)

    def test_estados_das_tarefas(self):
        ids = self.ids("widgets/tasks.svg")
        for estado in ESTADOS:
            for pos in POS:
                with self.subTest(estado=estado, pos=pos):
                    self.assertIn(f"{estado}-{pos}", ids)
        for lado in LADOS:
            for estado in ESTADOS:
                self.assertIn(f"{estado}-hint-{lado}-margin", ids)
            self.assertIn(f"group-expander-{lado}", ids)
        self.assertIn("hint-stretch-borders", ids)

    def test_tracos_das_tarefas(self):
        ids = self.ids("widgets/tasks.svg")
        esperados = {"focus": ("14", "2", "indicador"),
                     "focus-hover": ("14", "2", "indicador"),
                     "normal": ("6", "2", "prata_apagada"),
                     "minimized": ("4", "2", "prata_apagada")}
        for estado, (largura, altura, cor) in esperados.items():
            with self.subTest(estado=estado):
                tracos = [(e.get("width"), e.get("height"), e.get("fill"))
                          for e in ids[f"{estado}-bottom"].iter(f"{SVG}rect")
                          if e.get("width") == largura]
                self.assertEqual(tracos, [(largura, altura, f"#{self.tons[cor]}")])
        ponto = ids["attention-bottom"].find(f"{SVG}circle")
        self.assertEqual((ponto.get("r"), ponto.get("fill")),
                         ("2.5", f"#{self.tons['aviso']}"))

    def test_so_cores_da_paleta(self):
        permitidas = set(self.tons.values())
        for arquivo in self.tema.rglob("*.svg"):
            with self.subTest(arquivo=arquivo.name):
                texto = arquivo.read_text(encoding="utf-8")
                pinturas = re.findall(r'(?:fill|stroke|stop-color)="([^"]+)"', texto)
                for pintura in pinturas:
                    if pintura != "none" and not pintura.startswith("url("):
                        self.assertIn(pintura.lstrip("#"), permitidas)

    def test_sem_filtros(self):
        for arquivo in self.tema.rglob("*.svg"):
            tags = {e.tag for e in ET.parse(arquivo).iter()}
            for proibida in ("filter", "mask", "image"):
                self.assertNotIn(f"{SVG}{proibida}", tags, arquivo.name)

    def test_luz_atras_dos_icones(self):
        """On the panel there's no box behind an icon, only a light that dies before the edge."""
        # under the mouse, Plasma looks for focus-hover before hover
        casos = [("widgets/tasks.svg", e) for e in ("hover", "focus", "focus-hover")]
        casos += [("widgets/tabbar.svg", f"{lado}-active-tab") for lado in ("south", "east", "west")]
        for arquivo, estado in casos:
            with self.subTest(arquivo=arquivo, estado=estado):
                ids = self.ids(arquivo)
                centro = ids[f"{estado}-center"]
                nome = re.fullmatch(r"url\(#(.+)\)", centro.get("fill")).group(1)
                luz, = (g for g in self.svg(arquivo).iter(f"{SVG}radialGradient")
                        if g.get("id") == nome)
                x, y, w, h = (float(centro.get(a)) for a in ("x", "y", "width", "height"))
                self.assertEqual((float(luz.get("cx")), float(luz.get("cy"))),
                                 (x + w / 2, y + h / 2))
                self.assertLessEqual(float(luz.get("r")), 20)
                forcas = [float(s.get("stop-opacity")) for s in luz]
                self.assertEqual(forcas, sorted(forcas, reverse=True))
                self.assertEqual(forcas[-1], 0)

    def test_tarefas_sem_luz(self):
        """Same pieces and margins, or the icons would jump. Only the light and the line are gone."""
        com, sem = self.ids("widgets/tasks.svg"), self.ids("widgets/gratiaplena-tarefas.svg")
        self.assertEqual({i for i in com if not i.startswith("luz-")}, set(sem))
        for estado in ("normal", "hover", "focus", "focus-hover", "minimized"):
            for pos in POS:
                for forma in [e for e in sem[f"{estado}-{pos}"].iter() if e.get("fill")]:
                    self.assertEqual(float(forma.get("opacity", forma.get("fill-opacity", 1))), 0)
        self.assertIsNotNone(sem["attention-bottom"].find(f"{SVG}circle"))

    def test_tarefas_cabem_no_documento(self):
        raiz = self.svg("widgets/tasks.svg")
        for forma in raiz.iter(f"{SVG}rect"):
            self.assertLessEqual(float(forma.get("y")) + float(forma.get("height")),
                                 float(raiz.get("height")))

    def test_fundos_opacos(self):
        for nome, cor in (("solid/widgets/panel-background.svg", "obsidian"),
                          ("solid/widgets/tooltip.svg", "obsidian"),
                          *((nome, "obsidian") for nome in QUADROS)):
            centro = self.ids(nome)["center"]
            with self.subTest(nome=nome):
                self.assertEqual(centro.get("fill"), f"#{self.tons[cor]}")
                for atributo in ("opacity", "fill-opacity"):
                    self.assertIsNone(centro.get(atributo))

    def test_vidro_continua_legivel(self):
        """Over a fairly light gray. With a white window behind it the contrast drops (2.2 on
        the panel, 2.6 on the popups), but I wanted it see-through anyway.
        """
        for nome in VIDROS:
            with self.subTest(nome=nome):
                centro = self.ids(nome)["center"]
                self.assertLess(float(centro.get("fill-opacity")), 1)
                self.assertGreaterEqual(self.contraste_sobre(centro), 4.5)

    def test_texto_apagado_sobre_o_vidro(self):
        """The text's own opacity also eats contrast."""
        for arquivo, trecho, nome, minimo in (
                ("RelogioDaBarra.qml", r"containsMouse \? 1 : ([\d.]+)", "widgets/panel-background", 4),
                ("Calendario.qml", r"standaloneDayName[^}]*opacity: ([\d.]+)",
                 "dialogs/background", 3)):
            with self.subTest(arquivo):
                qml = (paleta.RAIZ / "tema" / "relogio" / arquivo).read_text(encoding="utf-8")
                opacidade = float(re.search(trecho, qml)[1])
                centro = self.ids(f"translucent/{nome}.svg")["center"]
                self.assertGreaterEqual(self.contraste_sobre(centro, opacidade), minimo)

    def contraste_sobre(self, centro, opacidade=1):
        """Between the silver text, at this opacity, and the glass over a light gray."""
        def misturar(cor, atras, quanto):
            return bytes(round(c * quanto + a * (1 - quanto)) for c, a in zip(cor, atras))

        self.assertEqual(centro.get("fill"), f"#{self.tons['obsidian']}")
        obsidian, silver = (bytes.fromhex(self.tons[nome]) for nome in ("obsidian", "silver"))
        fundo = misturar(obsidian, bytes([150] * 3), float(centro.get("fill-opacity")))
        return paleta.contraste(misturar(silver, fundo, opacidade).hex(), fundo.hex())

    def test_id_igual_a_pasta(self):
        dados = json.loads((self.tema / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(dados["KPlugin"]["Id"], "gratiaplena")
        self.assertEqual(dados["KPlugin"]["Id"], self.tema.name)
        self.assertEqual(dados["KPlugin"]["Name"], "Gratia Plena")

    def test_versao_unica(self):
        """The version is how Plasma knows its cached SVGs are stale."""
        self.assertEqual(estilo_do_plasma.VERSAO, "2.9")
        with tempfile.TemporaryDirectory() as pasta:
            for pacote in (self.tema, tema_global.gerar(self.tons, Path(pasta))):
                dados = json.loads((pacote / "metadata.json").read_text(encoding="utf-8"))
                self.assertEqual(dados["KPlugin"]["Version"], estilo_do_plasma.VERSAO)

    def test_plasmarc_com_desfoque_e_sem_transparencia_adaptavel(self):
        texto = (self.tema / "plasmarc").read_text(encoding="utf-8")
        self.assertIn("[AdaptiveTransparency]\nenabled=false", texto)
        self.assertIn("[BlurBehindEffect]\nenabled=true", texto)

    def test_colors_igual_ao_esquema(self):
        with tempfile.TemporaryDirectory() as pasta:
            esquema = esquema_de_cores.gerar(self.tons, Path(pasta))
            self.assertEqual((self.tema / "colors").read_bytes(), esquema.read_bytes())


class TesteGerarEstilo(unittest.TestCase):
    def test_gerar_escreve_em_plasma(self):
        with tempfile.TemporaryDirectory() as pasta:
            gerar_tema(pasta, cwd=pasta)
            tema = Path(pasta) / "plasma" / "desktoptheme" / "gratiaplena"
            self.assertTrue((tema / "widgets" / "tasks.svg").is_file())


if __name__ == "__main__":
    unittest.main()
