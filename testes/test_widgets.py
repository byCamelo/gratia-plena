"""The player, the calendar and the menu, opened off screen and actually clicked on."""

import importlib.util
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from gratia import paleta, widgets

AQUI = Path(__file__).parent


class TesteWidgets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pasta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(pasta.cleanup)
        cls.pasta = Path(pasta.name)
        cls.pacote, cls.relogio, cls.menu = widgets.gerar(paleta.carregar(), cls.pasta)
        cls.ui = cls.pacote / "contents" / "ui"

    def programa(self, nome, *argumentos):
        if importlib.util.find_spec("PySide6") is None:
            self.skipTest("sem PySide6 para abrir os widgets")
        fim = subprocess.run(
            [sys.executable, "-B", str(AQUI / nome), *map(str, argumentos)],
            capture_output=True, text=True, timeout=30,
            env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "LANGUAGE": "en",
                 "HOME": str(self.pasta),
                 "XDG_CONFIG_HOME": str(self.pasta), "XDG_CACHE_HOME": str(self.pasta),
                 "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nao-existe"})
        self.assertEqual(fim.returncode, 0, fim.stderr)
        return json.loads(fim.stdout.splitlines()[-1])

    def abrir(self, *faixa):
        return self.programa("abrir_player.py", self.pacote, *faixa)

    def test_favoritos_de_fabrica_nao_repetem_o_navegador(self):
        # Plasma turns preferred://filemanager into the browser, and Firefox showed up twice.
        xml = (self.menu / "contents" / "config" / "main.xml").read_text(encoding="utf-8")
        favoritos = re.search(r'name="favoritos".*?<default>(.*?)</default>', xml, re.S)[1].split(",")
        self.assertEqual([f for f in favoritos if f.startswith("preferred:")],
                         ["preferred://browser"])
        self.assertIn("org.kde.dolphin.desktop", favoritos)
        self.assertEqual(len(favoritos), len(set(favoritos)))

    def test_pacote(self):
        self.assertEqual(self.pacote,
                         self.pasta / "plasma" / "plasmoids" / "gratiaplena.player")
        dados = json.loads((self.pacote / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(dados["KPlugin"]["Id"], self.pacote.name)
        self.assertEqual(dados["KPackageStructure"], "Plasma/Applet")
        self.assertEqual({a.name for a in self.ui.iterdir()},
                         {"main.qml", "Player.qml", "cores.js"})

    def test_cores_vem_da_paleta(self):
        for arquivo in self.pasta.rglob("*.qml"):
            self.assertNotRegex(arquivo.read_text(encoding="utf-8"), r"#[0-9A-Fa-f]{6}")

    def test_controles(self):
        r = self.abrir("Salve Regina")
        self.assertEqual(r["avisos"], [])
        self.assertEqual(r["textos"], ["Salve Regina", "Artista · Álbum", "1:00", "4:00"])
        self.assertEqual(r["chamadas"],
                         ["Next", "PlayPause", "Previous", "shuffle 1", "repetir",
                          "volume 0.0", "volume 0.6", "trocar", "position", "Raise",
                          "volume 1.0"])
        self.assertTrue(0.3 < r["fracao"] < 0.9, r["fracao"])

        self.assertEqual(r["rolagem"], {"sobra": False, "andou": False, "depois": 0})
        self.assertGreaterEqual(r["folga"], 8, "a régua do volume encosta no repetir")

    def test_transmissao_ao_vivo(self):
        """No length, or a silly one: no end, no progress and no seeking."""
        for duracao in (0, 2**63 - 1):
            with self.subTest(duracao=duracao):
                r = self.abrir("Rádio", duracao, 3_723_000_000)
                self.assertEqual(r["avisos"], [])
                self.assertEqual(r["textos"], ["Rádio", "Artista · Álbum", "1:02:03"])
                self.assertNotIn("position", r["chamadas"])
                self.assertEqual(r["fracao"], 0)

    def test_mais_de_uma_hora(self):
        r = self.abrir("Missa", 7_200_000_000, 3_723_000_000)
        self.assertEqual(r["textos"][2:], ["1:02:03", "2:00:00"])

    def test_titulo_comprido_rola(self):
        r = self.abrir("Uma faixa com um título bem comprido, que não cabe de jeito nenhum")
        self.assertEqual(r["avisos"], [])
        self.assertEqual(r["rolagem"], {"sobra": True, "andou": True, "depois": 0})

    def test_sem_musica(self):
        r = self.abrir()
        self.assertEqual((r["avisos"], r["textos"]), ([], []))

    def test_calendario(self):
        self.assertEqual({a.name for a in (self.relogio / "contents" / "ui").iterdir()},
                         {"main.qml", "RelogioDaBarra.qml", "Calendario.qml", "dias_do_mes.js", "cores.js",
                          "horas_canonicas.js", "data_sem_ano.js", "RelogioDoSistema.qml"})
        r = self.programa("abrir_calendario.py", self.relogio)
        self.assertEqual(r["avisos"], [])
        self.assertEqual(r["titulos"], ["December 2026", "January 2027", "November 2026"])
        self.assertEqual(r["dias"][0][:3], ["29", "30", "1"])
        self.assertEqual({len(d) for d in r["dias"]}, {42})
        self.assertEqual(r["horas"], ["Matutinum", "Laudes", "Sexta", "Vesperæ",
                                      "Completorium"])

    def test_menu(self):
        dados = json.loads((self.menu / "metadata.json").read_text(encoding="utf-8"))
        # this is how the Meta key finds the menu
        self.assertEqual(dados["X-Plasma-Provides"], ["org.kde.plasma.launchermenu"])
        self.assertTrue((self.menu / "contents" / "config" / "main.xml").is_file())
        r = self.programa("abrir_menu.py", self.menu)
        self.assertEqual(r["avisos"], [])
        self.assertEqual(r["feito"], [
            "favorito Dolphin", "fechou", "jogo Outro", "fechou",
            "jogo novo Xadrez", "fechou",
            "busca K", "busca Ka", "busca Kat", "achado Kat 2", "fechou",
            "busca ", "fechou",
            "busca q", "achado q 1", "fechou", "busca qw", "busca qwe", "busca ",
            "sessao Desligar", "fechou"])
        antes, depois = r["categorias"]
        self.assertEqual(antes, [["Favorites", "bookmarks-symbolic"], ["Jogos", "folder"],
                                 ["Todos", "folder"]])
        self.assertEqual(depois, antes)
        self.assertEqual(r["sessao"], [0, 2])

    def test_fundo_do_menu_so_tem_o_canto_que_aparece(self):
        """The terminal's image, fully opened, would take 15 MB."""
        recorte = self.menu / "contents" / "images" / "oracoes.png"
        largura, altura = struct.unpack(">II", recorte.read_bytes()[16:24])
        qml = (self.menu / "contents" / "ui" / "Menu.qml").read_text(encoding="utf-8")
        sangria = -int(re.search(r"Image \{\s+anchors.fill: parent\s+anchors.margins: (-\d+)",
                                 qml)[1])
        self.assertEqual([largura, altura],
                         [int(re.search(rf"^    implicit{lado}: (\d+)$", qml, re.M)[1]) + 2 * sangria
                          for lado in ("Width", "Height")])
        if importlib.util.find_spec("PySide6") is None:
            self.skipTest("sem PySide6 para comparar os desenhos")
        from PySide6.QtGui import QImage
        inteira = QImage(str(paleta.RAIZ / "tema" / "terminal" / "oracoes.png"))
        self.assertEqual(QImage(str(recorte)), inteira.copy(
            inteira.width() - largura, inteira.height() - altura, largura, altura))

    def test_clique_que_fecha_nao_abre_de_novo(self):
        """The popup may lose focus and close before the click lands."""
        for pacote in (self.menu, self.relogio):
            with self.subTest(pacote.name):
                r = self.programa("abrir_widget.py", pacote)
                self.assertEqual(r["avisos"], [])
                self.assertEqual(r["feito"], [True, False, True, False])

    def test_trocar_de_programa_volta_ao_automatico(self):
        """Row 0. Every click shows a different app, and none is left out."""
        r = self.programa("abrir_widget.py", self.pacote)
        self.assertEqual(r["avisos"], [])
        for automatico, passos in r["feito"].items():
            with self.subTest(automatico=automatico):
                vistos = [automatico, *(nome for _, nome in passos)]
                self.assertTrue(all(a != b for a, b in zip(vistos, vistos[1:])), vistos)
                self.assertEqual(set(vistos), {"A", "B", "C"})
                self.assertIn([0, automatico], passos)

    def test_sem_musica_o_painel_nao_existe(self):
        """Or it would open an empty box at the edge of the screen. On a shared panel, it stays."""
        r = self.programa("abrir_widget.py", self.pacote)
        self.assertEqual(r["avisos"], [])
        self.assertEqual(r["painel"], {"sozinho": [True, False, True],
                                       "acompanhado": [True, True, True]})

    def test_grade_do_mes(self):
        codigo = (self.relogio / "contents" / "ui" / "dias_do_mes.js").read_text(encoding="utf-8")
        codigo = codigo.replace(".pragma library", "") + """
            print(JSON.stringify([[2027, 1, 1], [2028, 1, 0], [2026, 12, 0]].map(
                a => grade(...a).map(d => [d.dia, d.fora, d.domingo]))));"""
        if not shutil.which("gjs"):
            self.skipTest("sem gjs")
        fim = subprocess.run(["gjs", "-c", codigo], capture_output=True, text=True)
        fev27, fev28, jan27 = json.loads(fim.stdout)
        # February 2027 starts on a Monday and has 28 days
        self.assertEqual(fev27[0], [1, False, False])
        self.assertEqual(sum(not fora for _, fora, _ in fev27), 28)
        self.assertEqual(sum(not fora for _, fora, _ in fev28), 29)
        self.assertEqual(fev28[0], [30, True, True])
        self.assertEqual(sum(not fora for _, fora, _ in jan27), 31)


if __name__ == "__main__":
    unittest.main()
