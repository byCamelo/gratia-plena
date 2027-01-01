"""The wallpaper package: files, metadata, settings, and what it does once it's open."""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from gratia import paleta, wallpaper
from testes.casa_temporaria import RAIZ

UI = RAIZ / "tema" / "wallpaper" / "contents" / "ui"
# How long abrir_wallpaper.py waits. The scene lets go of the splash screen at 5 s, and the
# extra time is for when the machine is busy.
SEGUNDOS = 12
KCFG = "{http://www.kde.org/standards/kcfg/1.0}"


def em_gjs(bibliotecas, expressao):
    """Evaluates expressao after loading the .js files, minus the directive only QML understands."""
    partes = []
    for arquivo in bibliotecas:
        primeira, resto = arquivo.read_text(encoding="utf-8").split("\n", 1)
        if primeira != ".pragma library":
            raise AssertionError(f"{arquivo.name} começa com {primeira!r}")
        partes.append(resto)
    codigo = "\n".join([*partes, f"print(JSON.stringify({expressao}));"])
    fim = subprocess.run(["gjs", "-c", codigo], capture_output=True, text=True)
    if fim.returncode != 0 or fim.stderr:
        raise AssertionError(f"gjs saiu com {fim.returncode}: {fim.stderr}")
    return json.loads(fim.stdout)


class TestePacote(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tons = paleta.carregar()
        pasta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(pasta.cleanup)
        cls.destino = Path(pasta.name)
        cls.pacote = wallpaper.gerar(cls.tons, cls.destino)

    def codigo(self):
        return {a: a.read_text(encoding="utf-8")
                for a in self.pacote.rglob("*") if a.suffix in (".qml", ".js", ".xml")}

    def test_pasta(self):
        self.assertEqual(self.pacote, self.destino / "plasma" / "wallpapers" / "gratiaplena")

    def test_metadados(self):
        dados = json.loads((self.pacote / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(dados["KPackageStructure"], "Plasma/Wallpaper")
        self.assertEqual(dados["KPlugin"]["Id"], self.pacote.name)
        self.assertTrue(dados["KPlugin"]["Name"])
        self.assertTrue((self.pacote / "contents/ui/main.qml").is_file())

    def test_chaves_de_configuracao(self):
        raiz = ET.parse(self.pacote / "contents/config/main.xml").getroot()
        grupos = raiz.findall(f"{KCFG}group")
        self.assertEqual([g.get("name") for g in grupos], ["General"])
        self.assertEqual({e.get("name"): (e.get("type"), e.findtext(f"{KCFG}default"))
                          for e in grupos[0]},
                         {"Relogio": ("Bool", "false"), "HoraFixa": ("Int", "-1"),
                          "Evangelho": ("Bool", "true"), "DiaFixo": ("String", ""),
                          "LinguaDoEvangelho": ("String", "")})

    def test_so_usa_chaves_que_existem(self):
        usadas = {chave for texto in self.codigo().values()
                  for chave in re.findall(r"\bconfiguration\??\.(\w+)", texto)}
        self.assertEqual(usadas, {"Relogio", "HoraFixa", "Evangelho", "DiaFixo",
                                  "LinguaDoEvangelho"})

    def test_imagens(self):
        imagens = self.pacote / "contents/images"
        origens = {nome: wallpaper.DOLOROSA / arquivo
                   for arquivo, nome in wallpaper.DA_DOLOROSA.items()}
        origens["igreja.webp"] = wallpaper.IGREJA
        self.assertEqual({a.name for a in imagens.iterdir()}, set(origens))
        for nome, origem in origens.items():
            self.assertEqual((imagens / nome).read_bytes(), origem.read_bytes(), nome)
        pedidas = {nome for texto in self.codigo().values()
                   for nome in re.findall(r'"\.\./images/([\w.-]+)"', texto)}
        self.assertEqual(pedidas, set(origens))

    def test_arquivos_importados_existem(self):
        ui = self.pacote / "contents/ui"
        for arquivo, texto in self.codigo().items():
            for nome in re.findall(r'"([\w.]+\.(?:js|qml))"', texto):
                with self.subTest(arquivo=arquivo.name, nome=nome):
                    self.assertTrue((ui / nome).is_file())

    def test_main_so_depende_do_plasma(self):
        """An import that fails in main.qml crashes the lock screen: bare minimum only."""
        principal = (self.pacote / "contents/ui/main.qml").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^import (.+)$", principal, re.M),
                         ["QtQuick", "org.kde.plasma.plasmoid"])

    def test_cores_so_da_paleta(self):
        permitidas = {f"#{cor}" for cor in self.tons.values()}
        for arquivo, texto in self.codigo().items():
            with self.subTest(arquivo=arquivo.name):
                self.assertLessEqual(set(re.findall(r"#[0-9A-Fa-f]{3,8}\b", texto)), permitidas)
        # There are none in the source: they come from the palette, through cores.js.
        for arquivo in UI.iterdir():
            texto = arquivo.read_text(encoding="utf-8")
            with self.subTest(fonte=arquivo.name):
                self.assertNotRegex(texto, r"#[0-9A-Fa-f]{3,8}\b")
                self.assertNotRegex(texto, r'color: *"')


@unittest.skipUnless(importlib.util.find_spec("PySide6"), "AVISO: falta o PySide6")
@unittest.skipUnless(Path("/usr/lib64/qt6/qml/org/kde/plasma/plasmoid").is_dir(),
                     "AVISO: falta o módulo org.kde.plasma.plasmoid")
class TesteAoAbrir(unittest.TestCase):
    """"loading" holds Plasma's splash screen: it has to be on from the very start, and has to let
    go even if the scene never gets ready. This uses the real WallpaperItem.
    """

    @classmethod
    def setUpClass(cls):
        pasta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(pasta.cleanup)
        cls.raiz = Path(pasta.name)
        # The cases run together, because the ones waiting for the limit take over 5 s each.
        cls.processos = {"pronta": cls.abrir("pronta", 1920, 1080),
                         "sem tamanho": cls.abrir("sem tamanho", 0, 0),
                         "presa": cls.abrir("presa", 1920, 1080, "igreja.webp")}
        cls.addClassCleanup(lambda: [p.kill() for p in cls.processos.values()])

    @classmethod
    def abrir(cls, caso, largura, altura, presa=None):
        casa = cls.raiz / caso
        pacote = wallpaper.gerar(paleta.carregar(), casa)
        fim = []
        if presa:
            fifo = pacote / "contents/images" / presa
            fifo.unlink()
            os.mkfifo(fifo)
            fim = [fifo, wallpaper.IGREJA]
        return cls.processo(casa, pacote, largura, altura, *fim)

    @staticmethod
    def processo(casa, pacote, largura, altura, *fim):
        ambiente = {"PATH": os.environ["PATH"], "HOME": str(casa), "LANG": "pt_BR.UTF-8",
                    "XDG_RUNTIME_DIR": str(casa), "QT_QPA_PLATFORM": "offscreen",
                    "DBUS_SESSION_BUS_ADDRESS": "disabled:"}
        return subprocess.Popen(
            [sys.executable, "-B", RAIZ / "testes/abrir_wallpaper.py", pacote,
             str(largura), str(altura), str(SEGUNDOS), *fim],
            env=ambiente, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def historico(self, caso):
        return self.ler(self.processos[caso])

    def ler(self, processo, campo="historico"):
        saida, erros = processo.communicate(timeout=30)
        self.assertEqual(processo.returncode, 0, erros)
        dados = json.loads(saida)
        self.assertTrue(dados["wallpaper_item"])
        return dados[campo]

    def assertLimite(self, historico):
        solto = next(e for e in historico if not e["loading"])
        self.assertFalse(solto["resolvida"])
        self.assertTrue(4.5 < solto["segundos"] < SEGUNDOS, solto)

    def test_segura_ate_a_cena_ficar_pronta(self):
        historico = self.historico("pronta")
        self.assertTrue(historico[0]["loading"])
        self.assertFalse(historico[0]["resolvida"])
        for e in historico:
            self.assertEqual(e["loading"], not e["resolvida"], historico)
        self.assertTrue(historico[-1]["mostra"])
        self.assertLess(historico[-1]["segundos"], 4)

    def test_imagem_que_nunca_termina_nao_segura_para_sempre(self):
        historico = self.historico("presa")
        self.assertTrue(historico[0]["loading"])
        self.assertLimite(historico)
        # Qt can't read a WebP from a pipe, so it ends in an error. But it does end.
        self.assertTrue(historico[-1]["resolvida"], historico)

    def test_item_sem_tamanho_nao_segura_para_sempre(self):
        historico = self.historico("sem tamanho")
        self.assertTrue(historico[0]["loading"])
        self.assertFalse(historico[-1]["loading"])

    def vistas(self, *configuracoes):
        """What the wallpaper shows with each configuration, switched while it's open."""
        casa = self.raiz / "configurações"
        pacote = wallpaper.gerar(paleta.carregar(), casa)
        return self.ler(self.processo(casa, pacote, 1920, 1080, "--configuracao",
                                      *map(json.dumps, configuracoes)), "vistas")

    def test_sem_hora_fixa_a_cena_segue_o_relogio(self):
        """Without the key, or with -1, the hour isn't fixed: the next step is set up."""
        for configuracao, passo in (({"Relogio": True}, True),
                                    ({"Relogio": True, "HoraFixa": -1}, True),
                                    ({"Relogio": True, "HoraFixa": 840}, False)):
            with self.subTest(configuracao):
                self.assertEqual(self.vistas(configuracao), [{"relogio": True, "passo": passo}])

    def test_cada_lugar_com_a_sua_imagem(self):
        """With a clock, the church; without one, the Dolorosa, which is always moving and whose
        only text is the Gospel, if you want it. And it can change while it's open.
        """
        igreja, dolorosa = {"relogio": True, "passo": False}, {"relogio": False, "passo": True}
        com = {"Relogio": True, "HoraFixa": 840, "Evangelho": False}
        sem = {**com, "Relogio": False}
        self.assertEqual(self.vistas(com, sem, com), [igreja, dolorosa, igreja])
        self.assertEqual(self.vistas(sem, com), [dolorosa, igreja])
        self.assertEqual(self.vistas({**sem, "Evangelho": True}), [{"relogio": True, "passo": True}])

    @unittest.skipUnless(shutil.which("qsb-qt6"), "AVISO: falta o qsb-qt6")
    def test_efeito_de_luz_compilado_do_fonte(self):
        novo = self.raiz / "luz.qsb"
        subprocess.run(["qsb-qt6", "--qt6", "-o", novo, wallpaper.DOLOROSA / "luz.frag"], check=True)
        ler = lambda a: subprocess.run(["qsb-qt6", "-d", a], check=True, capture_output=True).stdout
        self.assertEqual(ler(wallpaper.DOLOROSA / "luz.frag.qsb"), ler(novo))

    def test_arquivo_quebrado_nao_derruba_o_bloqueio(self):
        """If main.qml doesn't load, Plasma's lock screen crashes and the session is stuck. No
        other file in the package is allowed to cause that.
        """
        casa = self.raiz / "quebrado"
        pacote = wallpaper.gerar(paleta.carregar(), casa)
        for arquivo in sorted((pacote / "contents/ui").iterdir()):
            if arquivo.name == "main.qml":
                continue
            bom = arquivo.read_text(encoding="utf-8")
            for defeito in ("erro de sintaxe", "ausente"):
                with self.subTest(arquivo=arquivo.name, defeito=defeito):
                    if defeito == "ausente":
                        arquivo.unlink()
                    else:
                        arquivo.write_text(bom + "\n}{\n", encoding="utf-8")
                    bloqueio, mesa = (
                        self.processo(casa, pacote, 1920, 1080, "--configuracao",
                                      json.dumps({"Relogio": relogio, "HoraFixa": 840}))
                        for relogio in (True, False))
                    historico = self.ler(bloqueio)
                    for h in (historico, self.ler(mesa)):
                        self.assertFalse(h[-1]["loading"])
                        self.assertLess(h[-1]["segundos"], 4)
                    if arquivo.name == "RelogioDoSistema.qml":  # we only lose the heads-up
                        self.assertTrue(historico[-1]["mostra"], historico)
                arquivo.write_text(bom, encoding="utf-8")


@unittest.skipUnless(shutil.which("gjs"), "AVISO: falta o gjs")
class TesteData(unittest.TestCase):
    def assertReduz(self, casos):
        saidas = em_gjs([UI / "data_sem_ano.js"], f"{json.dumps(list(casos))}.map(semAno)")
        for (entrada, esperada), saida in zip(casos.items(), saidas, strict=True):
            with self.subTest(padrao=entrada):
                self.assertEqual(saida, esperada)

    def test_tira_o_ano(self):
        self.assertReduz({
            "dddd, d 'de' MMMM 'de' yyyy": "dddd, d 'de' MMMM",      # pt_BR
            "dddd, MMMM d, yyyy": "dddd, MMMM d",                    # en_US
            "dddd, d. MMMM yyyy": "dddd, d. MMMM",                   # de_DE
            "yyyy年M月d日dddd": "M月d日dddd",                          # ja_JP
            "dddd, d MMMM yyyy 'г'.": "dddd, d MMMM",                # ru_RU
            "yyyy. MMMM d., dddd": "MMMM d., dddd",                  # hu_HU
            "dddd, yyyy. 'gada' d. MMMM": "dddd, d. MMMM",           # lv_LV
            "d MMMM yyyy, dddd": "d MMMM, dddd",                     # az_AZ
            "dddd d MMMM⹁ yyyy": "dddd d MMMM",                      # ff_GN, in Adlam
        })

    def test_na_duvida_fica_inteiro(self):
        self.assertReduz({p: p for p in (
            "", "dddd", "dddd, d MMMM", "yyyy", "MMMM yyyy", "d yyyy MMMM",
            "dddd, སྤྱི་ལོ་yyyy MMMM ཚེས་dd",  # dz_BT: the word before the year means "year"
            "d MMMM yyyy (yyyy)", "'yyyy' d MMMM")})


if __name__ == "__main__":
    unittest.main()
