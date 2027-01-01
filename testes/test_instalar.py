"""Installing and uninstalling in a fake home, with all that can go wrong along the way."""

import configparser
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gratia import atualizar, tema_global, icones, movimento, paleta, sistema
from testes.casa_temporaria import tema_pequeno

RAIZ = Path(__file__).resolve().parent.parent
FAMILIAS = "Inter,Inter Medium\nJetBrains Mono\nNoto Sans\n"
PLASMASHELL = "plasma-plasmashell.service"
BARRA = ".config/plasma-org.kde.plasma.desktop-appletsrc"


def foto(casa, com_a_guarda=False):
    """Everything at home, except the backup and the install record."""
    achados = {}
    for caminho in sorted(casa.rglob("*")):
        rel = caminho.relative_to(casa).as_posix()
        if rel.startswith(".local/share/gratiaplena") and not com_a_guarda:
            continue
        if caminho.is_symlink():
            achados[rel] = ("link", os.readlink(caminho))
        elif caminho.is_dir():
            achados[rel] = "pasta"
        else:
            achados[rel] = (caminho.stat().st_mode,
                            hashlib.sha256(caminho.read_bytes()).hexdigest())
    return achados


def gravar_ini(caminho, grupos, chave, valor):
    """Just like kwriteconfig6: changes the key in the group, or adds it."""
    texto = caminho.read_text() if caminho.exists() else ""
    linhas = texto.splitlines()
    secao = "".join(f"[{grupo}]" for grupo in grupos)
    if secao not in linhas:
        linhas.append(secao)
    inicio = linhas.index(secao) + 1
    fim = next((i for i in range(inicio, len(linhas)) if linhas[i].startswith("[")),
               len(linhas))
    grupo = [linha for linha in linhas[inicio:fim] if not linha.startswith(f"{chave}=")]
    linhas[inicio:fim] = [*grupo, f"{chave}={valor}"]
    caminho.write_text("\n".join(linhas) + "\n")


def ler_ini(caminho, grupos, chave):
    """The key's value, or None."""
    atual = None
    for linha in caminho.read_text().splitlines() if caminho.exists() else []:
        if linha.startswith("["):
            atual = linha
        elif (atual == "".join(f"[{grupo}]" for grupo in grupos)
              and linha.startswith(f"{chave}=")):
            return linha.partition("=")[2]
    return None


class ErroDeTeste(Exception):
    pass


class FluxoQuebrado(io.StringIO):
    """Like the output of "| tee" after tee died."""

    def write(self, _):
        raise BrokenPipeError(32, "Broken pipe")


def sinalizar(*sinais):
    for sinal in sinais:
        os.kill(os.getpid(), sinal)


class PlasmaFalso:
    """Logs the commands and messes up the config, like Plasma would."""

    def __init__(self, casa, familias=FAMILIAS, falhar=lambda n, comando: False,
                 saida_da_barra="", ao_chamar=lambda comando: None,
                 consultas_ate_sair=0, recusas_do_kwin=0, areas=None,
                 areas_tardam=0, salva_areas=True):
        self.casa = casa
        self.familias = familias
        self.falhar = falhar
        self.saida_da_barra = saida_da_barra
        self.ao_chamar = ao_chamar
        # how many times the name still looks taken after the stop
        self.consultas_ate_sair = consultas_ate_sair
        self.comandos = []
        self.barra_viva = True
        self.ao_religar = None
        # how many times KWin still can't find our effect
        self.recusas_do_kwin = recusas_do_kwin
        self.efeitos = {"slidingpopups", *movimento.SUBSTITUIDOS}
        self.areas = areas or [["org.kde.image", "file:///fotos/minha.jpg"]]
        # how many times Plasma, still starting up, answers with no desktops
        self.areas_tardam = areas_tardam
        self.salva_areas = salva_areas

    def __call__(self, comando):
        self.comandos.append(comando)
        if self.falhar(len(self.comandos), comando):
            raise ErroDeTeste(" ".join(comando))
        self.ao_chamar(comando)
        config = self.casa / ".config"
        match comando:
            case ["fc-list", *_]:
                return self.familias
            case ["systemctl", "--user", "stop", _]:
                # on exit, plasmashell rewrites its own config
                (self.casa / BARRA).write_text("gravado ao sair\n")
                self.barra_viva = False
            case ["busctl", *_]:
                self.consultas_ate_sair -= 1
                return f"b {'true' if self.consultas_ate_sair >= 0 else 'false'}\n"
            case ["systemctl", "--user", "start", _]:
                self.ao_religar = foto(self.casa)
                self.barra_viva = True
            case ["systemctl", "--user", "restart", _]:
                (self.casa / BARRA).write_text("barra nova, gravada ao sair\n" + "".join(
                    f"[Containments][{n}]\nwallpaperplugin={plugin}\n"
                    for n, (plugin, _) in enumerate(self.areas, 350) if self.salva_areas))
                self.barra_viva = True
            case ["plasma-apply-lookandfeel", *_]:
                (config / "kdedefaults").mkdir(exist_ok=True)
                (config / "kdedefaults" / "package").write_text("gratiaplena")
                (config / "ksplashrc").write_text("novo\n")
            case ["kwriteconfig6", "--file", nome, *grupos, "--key", chave, valor]:
                gravar_ini(config / nome, grupos[1::2], chave, valor)
            case ["plasma-apply-colorscheme", esquema]:
                # with the scheme already in use, the tool says yes and does nothing
                if ler_ini(config / "kdeglobals", ["General"], "ColorScheme") != esquema:
                    self.aplicar_cores(esquema)
            case ["plasma-changeicons", tema]:
                gravar_ini(config / "kdeglobals", ["Icons"], "Theme", tema)
            case ["plasma-apply-wallpaperimage", imagem]:
                self.areas = [["org.kde.image", f"file://{imagem}"] for _ in self.areas]
            case ["qdbus-qt6", "org.kde.KWin", "/Effects", metodo, *nomes]:
                return self.efeitos_do_kwin(metodo.rpartition(".")[2], *nomes)
            case ["qdbus-qt6", "org.kde.plasmashell", *_, atualizar.TROCAR_PAPEL]:
                return self.trocar_papel()
            case ["qdbus-qt6", "org.kde.plasmashell", *_]:
                (self.casa / BARRA).write_text("barra nova\n")
                return self.saida_da_barra
        return ""

    def aplicar_cores(self, esquema):
        """Copies the colors from the file to kdeglobals, with the scheme's name."""
        texto = (self.casa / f".local/share/color-schemes/{esquema}.colors").read_text()
        for chave, valor in (("ColorScheme", esquema),
                             ("ColorSchemeHash", hashlib.sha1(texto.encode()).hexdigest())):
            gravar_ini(self.casa / ".config/kdeglobals", ["General"], chave, valor)

    def efeitos_do_kwin(self, metodo, *nomes):
        match metodo:
            case "loadedEffects":
                return "".join(f"{nome}\n" for nome in sorted(self.efeitos))
            case "loadEffect":
                if nomes == (movimento.ID,) and self.recusas_do_kwin > 0:
                    self.recusas_do_kwin -= 1
                    return "false\n"
                novo = nomes[0] not in self.efeitos
                self.efeitos.add(nomes[0])
                return f"{str(novo).lower()}\n"
            case "unloadEffect":
                self.efeitos.discard(nomes[0])
        return ""

    def trocar_papel(self):
        resposta = {"trocadas": [], "nossas": [], "mantidas": []}
        self.areas_tardam -= 1
        for n, area in enumerate(self.areas if self.areas_tardam < 0 else [], 350):
            if area[0] == "gratiaplena":
                resposta["nossas"].append(n)
            elif area[0] == "org.kde.image" and area[1].endswith("/GratiaPlena/sexta.jpg"):
                area[0] = "gratiaplena"
                resposta["trocadas"].append(n)
            else:
                resposta["mantidas"].append(n)
        return json.dumps(resposta) + "\n"

    def posicao(self, *trechos):
        """Position of the first command that has all the snippets."""
        for i, comando in enumerate(self.comandos):
            if all(any(t in parte for parte in comando) for t in trechos):
                return i
        raise AssertionError(f"nenhum comando com {trechos}")

    def usou(self, programa):
        return any(comando[0].startswith(programa) for comando in self.comandos)


class ComCasa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build_pronto = tema_pequeno()

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.casa = Path(pasta.name) / "casa com espaço"
        self.dados = self.casa / ".local/share"
        self.guarda = self.dados / "gratiaplena"
        self.backup = self.guarda / "backup"
        self.desinstalador = self.guarda / "desinstalar.sh"
        self.build = self.build_pronto
        for rel, texto in {
            ".config/kdeglobals": "[KDE]\nLookAndFeelPackage=Dracula\n",
            ".config/kwinrc": "[org.kde.kdecoration2]\n",
            BARRA: "barra antiga\n",
            ".config/plasmashellrc": "[PlasmaViews]\n",
            ".config/gtk-3.0/settings.ini": "[Settings]\n",
            ".config/outro-programa": "não é do tema\n",
            ".local/share/aurorae/themes/Dracula/decoration.svg": "<svg/>",
            ".local/share/color-schemes/Dracula.colors": "[General]\n",
        }.items():
            (self.casa / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.casa / rel).write_text(texto)
        self.antes = foto(self.casa)
        self.plasma = PlasmaFalso(self.casa)
        self.pausas = []
        self.saida, self.erros = io.StringIO(), io.StringIO()
        for desvio in (contextlib.redirect_stdout(self.saida),
                       contextlib.redirect_stderr(self.erros)):
            desvio.__enter__()
            self.addCleanup(desvio.__exit__, None, None, None)

    def instalar(self, **opcoes):
        self.plasma = PlasmaFalso(self.casa, **opcoes)
        sistema.instalar(self.casa, self.build, self.plasma, esperar=self.pausas.append)

    def desinstalar(self, **opcoes):
        self.plasma = PlasmaFalso(self.casa, **opcoes)
        sistema.desinstalar(self.casa, self.plasma, esperar=self.pausas.append)

    def copiar_build(self):
        """A build just for this test, so it can be messed with."""
        self.build = self.casa.parent / "build"
        shutil.copytree(self.build_pronto, self.build)
        return self.build

    def arquivados(self):
        return sorted(p for p in self.guarda.glob("backup-*"))

    def conferir_intacta(self):
        """Nothing changed, the backup wasn't even created."""
        self.assertEqual(foto(self.casa), self.antes)
        self.assertFalse(self.guarda.exists())


class TesteInstalar(ComCasa):
    def test_sem_fontes_para_antes_de_tudo(self):
        with self.assertRaises(sistema.FaltaFonte) as erro:
            self.instalar(familias="Noto Sans\nInterstate\n")
        mensagem = str(erro.exception)
        self.assertIn("sudo dnf install rsms-inter-fonts jetbrains-mono-fonts\n", mensagem)
        self.assertNotIn("Gratia Serif", mensagem)
        self.conferir_intacta()
        self.assertEqual([c[0] for c in self.plasma.comandos], ["fc-list"])

    def test_sem_gratia_serif_no_build(self):
        shutil.rmtree(self.copiar_build() / "fonts")
        with self.assertRaises(sistema.FaltaFonte) as erro:
            self.instalar()
        self.assertIn("Gratia Serif", str(erro.exception))
        self.assertIn("catharsis-cormorant-garamond-fonts python3-fonttools",
                      str(erro.exception))
        self.assertNotIn("rsms-inter-fonts", str(erro.exception))
        self.conferir_intacta()

    def test_so_a_licenca_no_build_nao_vale_como_fonte(self):
        (self.copiar_build() / "fonts/GratiaSerif-SemiBold.otf").unlink()
        with self.assertRaisesRegex(sistema.FaltaFonte, "Gratia Serif"):
            self.instalar()
        self.conferir_intacta()

    def test_gratia_serif_ja_no_sistema_dispensa_a_pasta(self):
        shutil.rmtree(self.copiar_build() / "fonts")
        self.instalar(familias=FAMILIAS + "Gratia Serif\n")
        self.assertFalse((self.dados / "fonts").exists())

    def test_build_incompleto(self):
        for falta in ("barra.js", "wallpapers", "plasma", "kwin", "icons/GratiaPlena",
                      "plasma/wallpapers/gratiaplena/metadata.json",
                      "plasma/wallpapers/gratiaplena/contents/ui/main.qml"):
            with self.subTest(falta):
                caminho = self.copiar_build() / falta
                shutil.rmtree(caminho) if caminho.is_dir() else caminho.unlink()
                with self.assertRaises(sistema.BuildIncompleto):
                    self.instalar()
                self.conferir_intacta()
                shutil.rmtree(self.build)

    def test_backup_vem_antes_de_qualquer_copia(self):
        original, momentos = sistema.fazer_backup, []

        def espiar(casa):
            momentos.append((foto(casa), len(self.plasma.comandos)))
            return original(casa)

        with mock.patch.object(sistema, "fazer_backup", espiar):
            self.instalar()
        self.assertEqual(momentos, [(self.antes, 1)])  # only fc-list had run
        self.assertEqual(
            (self.backup / "arquivos/.config/kdeglobals").read_text(),
            "[KDE]\nLookAndFeelPackage=Dracula\n")
        self.assertIn("Backup criado", self.saida.getvalue())

    def test_copia_o_tema_inteiro_menos_a_barra(self):
        self.instalar()
        esperados = [p for p in self.build.rglob("*")
                     if p.is_file() and p.name != "barra.js"]
        self.assertGreater(len(esperados), 10)
        for origem in esperados:
            rel = origem.relative_to(self.build)
            self.assertEqual((self.dados / rel).read_bytes(), origem.read_bytes(), rel)
        self.assertEqual(list(self.casa.rglob("barra.js")), [])
        for rel in (icones.LANCADOR, "fonts/GratiaSerif-SemiBold.otf",
                    "icons/GratiaPlena/index.theme",
                    "plasma/wallpapers/gratiaplena/metadata.json",
                    "kwin/effects/gratiaplena_movimento/contents/code/main.js"):
            self.assertTrue((self.dados / rel).is_file(), rel)
        self.assertTrue(
            (self.dados / "icons/hicolor/scalable/apps/gratia-plena-menu.svg").is_file())
        self.assertTrue(
            (self.dados / "icons/hicolor/scalable/apps/gratia-plena-area.svg").is_file())

    def test_ordem_de_aplicacao(self):
        self.instalar()
        p = self.plasma
        imagem = str(self.dados / "wallpapers/GratiaPlena/sexta.jpg")
        posicoes = [
            p.comandos.index(["plasma-apply-lookandfeel", "-a", "gratiaplena"]),
            p.comandos.index(["plasma-apply-colorscheme", "GratiaPlena"]),
            p.comandos.index(["plasma-apply-desktoptheme", "gratiaplena"]),
            p.posicao("kwriteconfig6", "kwinrc"),
            p.posicao("kwriteconfig6", "kdeglobals"),
            p.comandos.index(["qdbus-qt6", "org.kde.KWin", "/KWin",
                              "org.kde.KWin.reconfigure"]),
            p.comandos.index(["qdbus-qt6", "org.kde.plasmashell", "/PlasmaShell",
                              "org.kde.PlasmaShell.evaluateScript",
                              (self.build / "barra.js").read_text()]),
            p.comandos.index(["plasma-apply-wallpaperimage", imagem]),
            p.comandos.index(["plasma-changeicons", "GratiaPlena"]),
            p.posicao("Effects.loadEffect", "gratiaplena_movimento"),
            p.posicao(atualizar.TROCAR_PAPEL),
        ]
        self.assertEqual(posicoes, sorted(posicoes))
        self.assertIn("Gratia Plena aplicado", self.saida.getvalue())
        # the panel only sees new fonts after a restart
        self.assertEqual(p.comandos[max(posicoes) + 1:], [
            ["systemctl", "--user", "reset-failed", PLASMASHELL],
            ["systemctl", "--user", "restart", PLASMASHELL]])

    def test_plasma_procura_o_icone_novo_antes_da_barra(self):
        self.instalar()
        self.assertLess(self.plasma.posicao("dbus-send", "KIconLoader.iconChanged"),
                        self.plasma.posicao("evaluateScript"))

    def test_valores_gravados(self):
        self.instalar()
        gravados = {}
        for comando in self.plasma.comandos:
            if comando[0] == "kwriteconfig6":
                _, _, arquivo, *grupos, _, chave, valor = comando
                self.assertEqual(comando[1::2], ["--file", *grupos[::2], "--key", valor])
                self.assertEqual(set(grupos[::2]), {"--group"})
                gravados[arquivo, "][".join(grupos[1::2]), chave] = valor
        cauda = "0,0,0,0,0,0,0,0,0,0,1"
        decoracao = "org.kde.kdecoration2"
        self.assertEqual(gravados, {
            ("kwinrc", decoracao, "library"): "org.kde.kwin.aurorae.v2",
            ("kwinrc", decoracao, "theme"): "__aurorae__svg__GratiaPlena",
            ("kwinrc", decoracao, "ButtonsOnLeft"): "",
            ("kwinrc", decoracao, "ButtonsOnRight"): "IAX",
            ("kdeglobals", "General", "font"): f"Inter,10,-1,5,400,{cauda}",
            ("kdeglobals", "General", "menuFont"): f"Inter,10,-1,5,400,{cauda}",
            ("kdeglobals", "General", "toolBarFont"): f"Inter,10,-1,5,400,{cauda}",
            ("kdeglobals", "General", "smallestReadableFont"): f"Inter,8,-1,5,400,{cauda}",
            ("kdeglobals", "General", "fixed"): f"JetBrains Mono,10,-1,5,400,{cauda}",
            ("kdeglobals", "WM", "activeFont"): f"Inter,10,-1,5,500,{cauda}",
            ("kdeglobals", "KDE", "AnimationDurationFactor"): "1.25",
            ("kwinrc", "Effect-slidingpopups", "SlideInTime"): "260",
            ("kwinrc", "Plugins", "gratiaplena_movimentoEnabled"): "true",
            ("kwinrc", "Plugins", "fadingpopupsEnabled"): "false",
            ("kwinrc", "Plugins", "scaleEnabled"): "false",
            ("kwinrc", "Plugins", "squashEnabled"): "false",
            ("kwinrc", "Plugins", "maximizeEnabled"): "false",
            ("systemsettingsrc", "KDE", "widgetStyle"): "Union",
            ("systemsettingsrc", "KDE", "unionStyle"): "gratiaplena",
            ("kscreenlockerrc", "Greeter", "WallpaperPlugin"): "gratiaplena",
            ("kscreenlockerrc", "Greeter][LnF][General", "alwaysShowClock"): "false",
            ("kscreenlockerrc", "Greeter][Wallpaper][gratiaplena][General", "Relogio"):
                "true",
        })

    def test_abertura_continua_a_do_usuario(self):
        """The global theme changes the splash screen, and the install gives it back."""
        config = self.casa / ".config"
        abertura, padrao = config / "ksplashrc", config / "kdedefaults/ksplashrc"
        texto = "[KSplash]\nTheme=a2n.kuro\n"
        for nome, preparar in {
            "sem nada": lambda: None,
            "escolhida": lambda: abertura.write_text(texto),
            "do tema global": lambda: (padrao.parent.mkdir(), padrao.write_text(texto)),
        }.items():
            with self.subTest(nome):
                preparar()
                antes = [c.read_text() if c.exists() else None for c in (abertura, padrao)]
                self.instalar(ao_chamar=lambda c: c[0] == "plasma-apply-lookandfeel" and (
                    padrao.parent.mkdir(exist_ok=True), padrao.write_text("trocada")))
                self.assertIn("plasma-apply-lookandfeel",
                              [c[0] for c in self.plasma.comandos])
                self.assertEqual(
                    [c.read_text() if c.exists() else None for c in (abertura, padrao)],
                    antes)
                self.desinstalar()
                shutil.rmtree(padrao.parent, ignore_errors=True)
                abertura.unlink(missing_ok=True)

    def test_abertura_atras_de_um_link(self):
        alvo = self.casa.parent / "dotfiles-ksplashrc"
        alvo.write_text("[KSplash]\nTheme=a2n.kuro\n")
        abertura = self.casa / ".config/ksplashrc"
        abertura.symlink_to(alvo)
        self.instalar()
        self.assertTrue(abertura.is_symlink())
        self.assertEqual(alvo.read_text(), "[KSplash]\nTheme=a2n.kuro\n")

    def test_sem_barra_avisa_e_continua(self):
        self.instalar(saida_da_barra="SEM_BARRA\n")
        self.assertTrue(self.plasma.usou("plasma-apply-wallpaperimage"))
        self.assertIn("barra", self.erros.getvalue())
        self.assertIn("Gratia Plena aplicado", self.saida.getvalue())

    def test_arquivo_de_outra_pessoa_no_caminho(self):
        casos = {
            "arquivo": lambda c: c.write_text("meu"),
            "pasta": lambda c: c.mkdir(),
            "link quebrado": lambda c: c.symlink_to("nada"),
        }
        alvo = self.dados / "color-schemes/GratiaPlena.colors"
        for nome, criar in casos.items():
            with self.subTest(nome):
                criar(alvo)
                antes = foto(self.casa)
                with self.assertRaises(sistema.ArquivoExistente) as erro:
                    self.instalar()
                self.assertIn(str(alvo), str(erro.exception))
                self.assertEqual(foto(self.casa), antes)
                self.assertFalse(self.guarda.exists())
                alvo.rmdir() if nome == "pasta" else alvo.unlink()

    def test_arquivo_no_lugar_de_uma_pasta(self):
        (self.dados / "wallpapers").write_text("não sou pasta")
        self.antes = foto(self.casa)
        with self.assertRaises(sistema.ArquivoExistente):
            self.instalar()
        self.conferir_intacta()

    def test_link_para_pasta_para_antes_de_mudar(self):
        fora = self.casa.parent / "fora"
        fora.mkdir()
        (self.casa / ".config/gtk-4.0").symlink_to(fora)
        self.antes = foto(self.casa)
        with self.assertRaises(sistema.LinkParaPasta):
            self.instalar()
        self.conferir_intacta()
        self.assertFalse(self.plasma.usou("plasma-apply"))

    def test_backup_danificado_para_antes_de_mudar(self):
        self.instalar()
        (self.backup / "arquivos/.config/kwinrc").write_text("estragado")
        antes = foto(self.casa)
        with self.assertRaises(sistema.BackupDanificado):
            self.instalar()
        self.assertEqual(foto(self.casa), antes)
        self.assertEqual(self.plasma.comandos, [])

    def test_registro_ilegivel_para_antes_de_mudar(self):
        self.instalar()
        registro = self.guarda / "instalados.json"
        for texto in ("{", "[]", '{"arquivos": [1], "pastas": []}',
                      '{"arquivos": ["a"], "pastas": [], "valores": 1}'):
            with self.subTest(texto):
                registro.write_text(texto)
                antes = foto(self.casa)
                for acao in (self.instalar, self.desinstalar):
                    with self.assertRaises(sistema.BackupDanificado):
                        acao()
                self.assertEqual(foto(self.casa), antes)
                self.assertFalse(self.plasma.usou("systemctl"))

    def test_instalar_duas_vezes(self):
        self.instalar()
        manifesto = (self.backup / "manifesto.json").read_bytes()
        self.saida.truncate(0)
        # the theme's new version brings one more file and loses another
        build = self.copiar_build()
        (build / "color-schemes/Extra.colors").write_text("novo")
        (build / "aurorae/themes/GratiaPlena/close.svg").unlink()
        self.instalar()
        self.assertEqual((self.backup / "manifesto.json").read_bytes(), manifesto)
        self.assertNotIn("Backup criado", self.saida.getvalue())
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)


class TesteFalha(ComCasa):
    def test_falha_no_meio_restaura(self):
        self.instalar()
        total = self.plasma.posicao("reset-failed")  # from here on, it's installed
        # KWin effects that fail don't block the install: test_atualizar.py
        toleradas = {n for n, comando in enumerate(self.plasma.comandos, 1)
                     if "/Effects" in comando}
        self.desinstalar()
        shutil.rmtree(self.guarda)
        for n in sorted(set(range(2, total + 1)) - toleradas):  # the first one is fc-list
            with self.subTest(comando=n):
                with self.assertRaises(ErroDeTeste):
                    self.instalar(falhar=lambda i, _, n=n: i == n)
                self.assertEqual(foto(self.casa), self.antes)
                self.assertTrue(self.plasma.barra_viva)
                depois = [c[0] for c in self.plasma.comandos[n:]]
                self.assertEqual(depois, ["systemctl", "busctl", "systemctl", "systemctl",
                                          "qdbus-qt6", "dbus-send", "dbus-send",
                                          *["qdbus-qt6"] * 6])
                self.assertEqual(self.plasma.efeitos,
                                 {"slidingpopups", *movimento.SUBSTITUIDOS})
                self.assertEqual(self.plasma.comandos[n][2], "stop")
                # no old backup in the way of the next install
                self.assertFalse(self.backup.exists())
                self.assertEqual(len(self.arquivados()), 1)
                self.assertFalse((self.guarda / "instalados.json").exists())
                shutil.rmtree(self.guarda)
        self.assertNotIn("Gratia Plena aplicado",
                         self.saida.getvalue().split("Backup criado", 2)[2])

    @contextlib.contextmanager
    def copia_interrompida(self, acao):
        """Runs acao in place of the fifth theme file copied."""
        copiar, feitas = shutil.copyfile, []

        def trocada(origem, destino, **opcoes):
            if Path(origem).is_relative_to(self.build):
                feitas.append(destino)
                if len(feitas) == 5:
                    acao()
            return copiar(origem, destino, **opcoes)

        with mock.patch.object(shutil, "copyfile", trocada):
            yield

    def encher_o_disco(self):
        raise OSError("disco cheio")

    def test_falha_na_copia_restaura(self):
        """Nothing was applied, so nobody touches the config or the panel."""
        with self.copia_interrompida(self.encher_o_disco), \
                mock.patch.object(sistema, "restaurar") as restaurar, \
                self.assertRaisesRegex(OSError, "disco cheio"):
            self.instalar()
        self.assertEqual(foto(self.casa), self.antes)
        self.assertFalse(self.plasma.usou("systemctl"))
        self.assertEqual([c[0] for c in self.plasma.comandos], ["fc-list"])
        restaurar.assert_not_called()
        self.assertFalse(self.backup.exists())
        self.assertEqual(len(self.arquivados()), 1)
        self.assertFalse((self.guarda / "instalados.json").exists())
        self.assertIn("Configuração idêntica ao backup", self.saida.getvalue())

    def instalar_pela_metade(self):
        """An install that fails and can't roll back either."""
        with mock.patch.object(sistema, "restaurar", side_effect=OSError("x")), \
                self.assertRaises(ErroDeTeste):
            self.instalar(falhar=lambda _, c: c[0] == "plasma-apply-colorscheme")

    def test_falha_na_copia_com_a_configuracao_ja_mudada(self):
        """After a half-done install: a full restore."""
        self.instalar_pela_metade()
        with self.copia_interrompida(self.encher_o_disco), \
                self.assertRaisesRegex(OSError, "disco cheio"):
            self.instalar()
        self.assertEqual(foto(self.casa), self.antes)
        self.assertEqual([c[0] for c in self.plasma.comandos],
                         ["fc-list", "systemctl", "busctl", "systemctl", "systemctl",
                          "qdbus-qt6", "dbus-send", "dbus-send", *["qdbus-qt6"] * 6])

    def test_tema_sai_antes_de_restaurar(self):
        """Maybe it's the theme's own files that are filling up the disk."""
        restaurar, havia = sistema.restaurar, []

        def espiar(casa):
            havia.append((self.dados / "wallpapers/GratiaPlena/sexta.jpg").exists())
            restaurar(casa)

        with mock.patch.object(sistema, "restaurar", espiar), \
                self.assertRaises(ErroDeTeste):
            self.instalar(falhar=lambda _, c: c[0] == "plasma-apply-colorscheme")
        self.assertEqual(havia, [False])

    def test_interrupcao_tambem_restaura(self):
        def interromper(n, comando):
            if comando[0] == "plasma-apply-desktoptheme":
                raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.instalar(falhar=interromper)
        self.assertEqual(foto(self.casa), self.antes)

    def test_instalacao_pela_metade_recomeca_do_zero(self):
        """It doesn't count as installed: the next one applies the whole theme."""
        self.instalar_pela_metade()
        self.instalar()
        self.assertTrue(self.plasma.usou("plasma-apply-lookandfeel"))
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)

    def test_falha_depois_de_uma_pela_metade_volta_ao_inicio(self):
        self.instalar_pela_metade()
        with self.assertRaises(ErroDeTeste):
            self.instalar(falhar=lambda _, c: c[0] == "plasma-apply-colorscheme")
        self.assertEqual(foto(self.casa), self.antes)

    def test_restauracao_que_falha_religa_a_barra_e_explica(self):
        with mock.patch.object(sistema, "restaurar", side_effect=OSError("sem espaço")), \
                self.assertRaises(ErroDeTeste) as erro:
            self.instalar(falhar=lambda _, c: c[0] == "plasma-apply-colorscheme")
        self.assertTrue(self.plasma.barra_viva)
        self.assertEqual(self.plasma.comandos[-1],
                         ["systemctl", "--user", "start", PLASMASHELL])
        nota = "\n".join(erro.exception.__notes__)
        self.assertIn("sem espaço", nota)
        self.assertIn(str(self.desinstalador), nota)
        self.assertIn(str(self.backup), nota)
        self.assertTrue((self.backup / "manifesto.json").exists())
        # the path shown in the message works
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)

    def test_sem_parar_a_barra_nao_restaura(self):
        """With plasmashell alive, it would undo the restore on exit."""
        self.instalar()
        instalado = foto(self.casa)
        with self.assertRaises(ErroDeTeste):
            self.desinstalar(falhar=lambda _, c: "stop" in c)
        self.assertEqual(foto(self.casa), instalado)
        self.assertEqual(self.plasma.comandos[-1][2], "start")
        self.assertTrue(self.backup.exists())
        self.assertNotIn("Configuração idêntica ao backup", self.saida.getvalue())


class TesteInterrupcao(ComCasa):
    SINAIS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)

    def setUp(self):
        super().setUp()
        self.tratadores = self.ler_tratadores()

    def ler_tratadores(self):
        return [signal.getsignal(s) for s in self.SINAIS]

    def test_sinal_durante_a_instalacao_restaura(self):
        for sinal in self.SINAIS:
            for programa in ("plasma-apply-desktoptheme", "kwriteconfig6"):
                with self.subTest(sinal=sinal.name, programa=programa):
                    def enviar(comando):
                        if comando[0] == programa:
                            sinalizar(sinal)
                    with self.assertRaises(KeyboardInterrupt):
                        self.instalar(ao_chamar=enviar)
                    self.assertEqual(foto(self.casa), self.antes)
                    self.assertTrue(self.plasma.barra_viva)
                    self.assertEqual(self.ler_tratadores(), self.tratadores)
                    shutil.rmtree(self.guarda)

    def test_sinal_durante_a_copia(self):
        with TesteFalha.copia_interrompida(self, lambda: sinalizar(signal.SIGTERM)), \
                self.assertRaises(KeyboardInterrupt):
            self.instalar()
        self.assertEqual(foto(self.casa), self.antes)
        self.assertFalse(self.plasma.usou("systemctl"))

    def test_sinal_logo_depois_de_outra_falha(self):
        """There's no gap between the failure and the start of the restore either."""
        ignorar, enviados = sistema._ignorar_sinais, []

        def atrasada():
            if not enviados:
                enviados.append(True)
                sinalizar(signal.SIGINT)
            ignorar()

        with mock.patch.object(sistema, "_ignorar_sinais", atrasada), \
                self.assertRaises(KeyboardInterrupt):
            self.instalar(falhar=lambda _, c: c[0] == "plasma-apply-colorscheme")
        self.assertTrue(enviados)
        self.assertEqual(foto(self.casa), self.antes)
        self.assertTrue(self.plasma.barra_viva)

    def test_mais_sinais_durante_a_restauracao(self):
        """Hammering Ctrl+C or closing the terminal won't stop what already started."""
        restaurar = sistema.restaurar

        def interrompida(casa):
            sinalizar(*self.SINAIS)
            restaurar(casa)
            sinalizar(*self.SINAIS)

        def enviar(comando):
            if comando[0] == "plasma-apply-colorscheme":
                sinalizar(signal.SIGINT)
            elif comando[0] in ("systemctl", "busctl", "dbus-send"):
                if comando != sistema.RELER_ICONES:
                    sinalizar(*self.SINAIS)

        with mock.patch.object(sistema, "restaurar", interrompida):
            with self.assertRaises(KeyboardInterrupt):
                self.instalar(ao_chamar=enviar)
            self.assertEqual(foto(self.casa), self.antes)
            self.assertTrue(self.plasma.barra_viva)
            self.assertFalse(self.backup.exists())
            self.assertEqual(self.ler_tratadores(), self.tratadores)

            self.instalar()
            self.desinstalar(ao_chamar=enviar)
        self.assertEqual(foto(self.casa), self.antes)
        self.assertTrue(self.plasma.barra_viva)
        self.assertEqual(self.ler_tratadores(), self.tratadores)

    def test_sinal_ja_ignorado_continua_ignorado(self):
        """With nohup, closing the terminal doesn't interrupt it."""
        anterior = signal.signal(signal.SIGHUP, signal.SIG_IGN)
        self.addCleanup(signal.signal, signal.SIGHUP, anterior)
        self.instalar(ao_chamar=lambda _: sinalizar(signal.SIGHUP))
        self.assertIn("Gratia Plena aplicado", self.saida.getvalue())
        self.assertEqual(signal.getsignal(signal.SIGHUP), signal.SIG_IGN)

    def test_tratadores_voltam_depois_do_sucesso(self):
        self.instalar()
        self.assertEqual(self.ler_tratadores(), self.tratadores)


class TesteSaidaQuebrada(ComCasa):
    def test_saida_quebrada_nao_impede_a_restauracao(self):
        with contextlib.redirect_stdout(FluxoQuebrado()), \
                contextlib.redirect_stderr(FluxoQuebrado()):
            with self.assertRaises(ErroDeTeste):
                self.instalar(falhar=lambda _, c: c[0] == "plasma-apply-colorscheme")
            self.assertEqual(foto(self.casa), self.antes)
            self.assertTrue(self.plasma.barra_viva)
            self.assertFalse(self.backup.exists())

            self.instalar()
            # the warnings also fail to be written
            with self.assertRaises(sistema.BarraNaoVoltou):
                self.desinstalar(falhar=lambda _, c: "start" in c or "dbus" in c[0])
        self.assertEqual(foto(self.casa), self.antes)
        self.assertFalse(self.backup.exists())

    def test_processo_com_o_leitor_morto(self):
        """The "./install.sh 2>&1 | tee log" case with a dead tee."""
        codigo = """
import sys
from pathlib import Path
from unittest import mock
from gratia import sistema
from testes.test_instalar import PlasmaFalso
casa, build = map(Path, sys.argv[1:])
def falhar(n, comando):
    if comando[0] == "plasma-apply-colorscheme":
        raise sistema.ComandoFalhou("parou")
with mock.patch.object(sistema, "BUILD", build):
    sys.exit(sistema.main(["instalar", str(casa)], PlasmaFalso(casa, falhar=falhar)))
"""
        leitura, escrita = os.pipe()
        os.close(leitura)
        try:
            fim = subprocess.run(
                [sys.executable, "-B", "-c", codigo, str(self.casa), str(self.build)],
                stdout=escrita, stderr=escrita, cwd=RAIZ)
        finally:
            os.close(escrita)
        self.assertEqual(foto(self.casa), self.antes)
        self.assertEqual(fim.returncode, 1)


class TesteBarraParada(ComCasa):
    """Only restores when it's certain no plasmashell is open."""

    def conferir_recusa(self, acao, **opcoes):
        with self.assertRaises(Exception) as erro:
            acao(**opcoes)
        self.assertEqual(self.plasma.comandos[-1],
                         ["systemctl", "--user", "start", PLASMASHELL])
        self.assertTrue((self.backup / "manifesto.json").exists())
        self.assertEqual(self.arquivados(), [])
        self.assertNotIn("Configuração idêntica ao backup", self.saida.getvalue())
        return "\n".join([str(erro.exception), *erro.exception.__notes__])

    def test_plasmashell_fora_do_servico(self):
        self.instalar()
        instalado = foto(self.casa)
        with mock.patch.object(sistema, "restaurar") as restaurar:
            texto = self.conferir_recusa(self.desinstalar, consultas_ate_sair=10**6)
        restaurar.assert_not_called()
        self.assertIn("plasmashell continua aberto", texto)
        self.assertIn(str(self.desinstalador), texto)
        self.assertTrue(self.pausas)
        self.assertLess(sum(self.pausas), 15)
        # only what plasmashell itself wrote on exit changed; the theme stayed
        agora = foto(self.casa)
        self.assertEqual({r for r in agora if agora[r] != instalado.get(r)}, {BARRA})
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)

    def test_instalacao_que_falha_com_plasmashell_fora_do_servico(self):
        with mock.patch.object(sistema, "restaurar") as restaurar:
            texto = self.conferir_recusa(
                self.instalar, consultas_ate_sair=10**6,
                falhar=lambda _, c: c[0] == "plasma-apply-colorscheme")
        restaurar.assert_not_called()
        self.assertIn("plasma-apply-colorscheme", texto)
        self.assertIn("plasmashell continua aberto", texto)

    def test_espera_o_plasmashell_sair(self):
        self.instalar()
        self.desinstalar(consultas_ate_sair=3)
        self.assertEqual(len(self.pausas), 3)
        self.assertEqual(foto(self.casa), self.antes)

    def test_consulta_que_falha(self):
        respostas = {
            "comando com erro": lambda n, c: c[0] == "busctl",
            "resposta estranha": None,
        }
        for nome, falhar in respostas.items():
            with self.subTest(nome):
                self.instalar()
                self.saida.truncate(0)
                if falhar:
                    texto = self.conferir_recusa(self.desinstalar, falhar=falhar)
                else:
                    with mock.patch.object(PlasmaFalso, "__call__", autospec=True,
                                           side_effect=self.responder_estranho):
                        texto = self.conferir_recusa(self.desinstalar)
                self.assertIn("confirmar", texto)

    @staticmethod
    def responder_estranho(plasma, comando):
        plasma.comandos.append(comando)
        return ""


class TesteDesinstalar(ComCasa):
    def test_desinstalar_remove_so_o_tema(self):
        self.instalar()
        self.assertTrue((self.dados / "aurorae/themes/GratiaPlena").is_dir())
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)
        self.assertTrue((self.dados / "aurorae/themes/Dracula/decoration.svg").is_file())
        self.assertIn("Configuração idêntica ao backup", self.saida.getvalue())

    def test_ordem_e_avisos(self):
        self.instalar()
        self.desinstalar()
        self.assertEqual(self.plasma.comandos, [
            ["systemctl", "--user", "stop", PLASMASHELL],
            ["busctl", "--user", "call", "org.freedesktop.DBus",
             "/org/freedesktop/DBus", "org.freedesktop.DBus", "NameHasOwner", "s",
             "org.kde.plasmashell"],
            ["systemctl", "--user", "reset-failed", PLASMASHELL],
            ["systemctl", "--user", "start", PLASMASHELL],
            ["qdbus-qt6", "org.kde.KWin", "/KWin", "org.kde.KWin.reconfigure"],
            ["dbus-send", "--session", "--type=signal", "/KGlobalSettings",
             "org.kde.KGlobalSettings.notifyChange", "int32:0", "int32:0"],
            ["dbus-send", "--session", "--type=signal", "/KIconLoader",
             "org.kde.KIconLoader.iconChanged", "int32:0"],
            # new ones in first: never a moment without animations
            *(["qdbus-qt6", "org.kde.KWin", "/Effects",
               "org.kde.kwin.Effects.loadEffect", efeito]
              for efeito in ("fadingpopups", "scale", "squash", "maximize")),
            ["qdbus-qt6", "org.kde.KWin", "/Effects",
             "org.kde.kwin.Effects.unloadEffect", "gratiaplena_movimento"],
            ["qdbus-qt6", "org.kde.KWin", "/Effects",
             "org.kde.kwin.Effects.reconfigureEffect", "slidingpopups"],
        ])
        # the config was already restored when the panel came back
        config = {r: v for r, v in self.plasma.ao_religar.items()
                  if r.startswith(".config")}
        self.assertEqual(config, {r: v for r, v in self.antes.items()
                                  if r.startswith(".config")})

    def test_nao_remove_o_que_o_usuario_criou(self):
        self.instalar()
        meu = self.dados / "wallpapers/GratiaPlena/minha.jpg"
        meu.write_text("minha")
        (self.dados / "icons/hicolor/scalable/apps/outro.svg").write_text("<svg/>")
        self.desinstalar()
        self.assertEqual(meu.read_text(), "minha")
        self.assertTrue(
            (self.dados / "icons/hicolor/scalable/apps/outro.svg").is_file())
        self.assertFalse((self.dados / "wallpapers/GratiaPlena/sexta.jpg").exists())
        self.assertFalse((self.dados / "fonts").exists())

    def test_pasta_do_usuario_no_lugar_de_um_arquivo_do_tema(self):
        self.instalar()
        trocado = self.dados / "color-schemes/GratiaPlena.colors"
        trocado.unlink()
        trocado.mkdir()
        (trocado / "meu").write_text("meu")
        self.desinstalar()
        self.assertEqual((trocado / "meu").read_text(), "meu")
        self.assertFalse(self.backup.exists())

    def test_pasta_vazia_que_ja_existia_fica(self):
        (self.dados / "wallpapers").mkdir()
        self.antes = foto(self.casa)
        self.instalar()
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)

    def test_backup_e_arquivado_e_o_ciclo_recomeca(self):
        self.instalar()
        primeiro = (self.backup / "manifesto.json").read_bytes()
        self.desinstalar()
        self.assertFalse(self.backup.exists())
        (self.casa / ".config/kdeglobals").write_text("mudei entre as instalações\n")
        self.antes = foto(self.casa)
        self.instalar()
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)
        arquivados = self.arquivados()
        self.assertEqual(len(arquivados), 2)
        for pasta in arquivados:
            self.assertRegex(pasta.name, r"^backup-\d{8}-\d{6}$")
        self.assertEqual((arquivados[0] / "manifesto.json").read_bytes(), primeiro)

    def test_sem_backup_ou_danificado_nao_mexe_em_nada(self):
        with self.assertRaises(sistema.SemBackup):
            self.desinstalar()
        self.assertEqual(self.plasma.comandos, [])
        self.instalar()
        (self.backup / "arquivos/.config/kwinrc").write_text("estragado")
        antes = foto(self.casa)
        with self.assertRaises(sistema.BackupDanificado):
            self.desinstalar()
        self.assertEqual(self.plasma.comandos, [])
        self.assertEqual(foto(self.casa), antes)

    def test_diferenca_depois_de_restaurar_nao_arquiva(self):
        self.instalar()
        with mock.patch.object(sistema, "conferir", return_value=[".config/kwinrc"]), \
                self.assertRaisesRegex(sistema.RestauracaoIncompleta, "kwinrc"):
            self.desinstalar()
        self.assertTrue(self.plasma.barra_viva)
        self.assertTrue(self.backup.exists())
        self.assertNotIn("Configuração idêntica ao backup", self.saida.getvalue())
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)

    def test_aviso_que_falha_nao_impede_a_remocao(self):
        self.instalar()
        self.desinstalar(falhar=lambda _, c: "dbus" in c[0])
        self.assertEqual(foto(self.casa), self.antes)
        self.assertFalse(self.backup.exists())
        self.assertIn("dbus-send --session", self.erros.getvalue())


class TesteLinhaDeComando(ComCasa):
    def rodar(self, *argumentos, **opcoes):
        self.plasma = PlasmaFalso(self.casa, **opcoes)
        with mock.patch.object(sistema, "BUILD", self.build):
            return sistema.main(list(argumentos), self.plasma)

    def test_instalar_e_desinstalar(self):
        self.assertEqual(self.rodar("instalar", str(self.casa)), 0)
        self.assertEqual(self.rodar("desinstalar", str(self.casa)), 0)
        self.assertEqual(foto(self.casa), self.antes)
        linhas = self.saida.getvalue().splitlines()
        for frase in ("Backup criado", "Gratia Plena aplicado",
                      "Configuração idêntica ao backup"):
            self.assertIn(frase, linhas)

    def test_erro_vira_mensagem_e_codigo(self):
        self.assertEqual(self.rodar("desinstalar", str(self.casa)), 1)
        self.assertIn("não há backup", self.erros.getvalue())
        self.assertEqual(self.rodar("instalar", str(self.casa), familias=""), 1)
        self.assertIn("sudo dnf install", self.erros.getvalue())

    def test_sinais_tem_codigo_proprio(self):
        for sinal, codigo in ((signal.SIGINT, 130), (signal.SIGTERM, 143),
                              (signal.SIGHUP, 129)):
            def enviar(comando):
                if comando[0] == "plasma-apply-colorscheme":
                    sinalizar(sinal)
            with self.subTest(sinal.name):
                self.assertEqual(
                    self.rodar("instalar", str(self.casa), ao_chamar=enviar), codigo)
                self.assertEqual(foto(self.casa), self.antes)

    def test_restauracao_que_nao_termina_diz_o_que_fazer(self):
        """On install and on removal: where the backup is and how to try again."""
        def quebrar_tema(_, comando):
            if comando[0] == "plasma-apply-colorscheme":
                raise sistema.ComandoFalhou("tema quebrado")
        problemas = {
            "erro": mock.patch.object(sistema, "restaurar", side_effect=OSError("x")),
            "interrompida": mock.patch.object(sistema, "restaurar",
                                              side_effect=KeyboardInterrupt),
            "difere": mock.patch.object(sistema, "conferir", return_value=["kwinrc"]),
        }
        for nome, problema in problemas.items():
            with self.subTest(nome):
                with problema:
                    self.assertNotEqual(
                        self.rodar("instalar", str(self.casa), falhar=quebrar_tema), 0)
                self.assertIn("tema quebrado", self.erros.getvalue())
                self.conferir_instrucoes()
                self.assertEqual(self.rodar("instalar", str(self.casa)), 0)
                with problema:
                    self.assertNotEqual(self.rodar("desinstalar", str(self.casa)), 0)
                self.conferir_instrucoes()
                self.assertEqual(self.rodar("desinstalar", str(self.casa)), 0)
                self.assertEqual(foto(self.casa), self.antes)

    def conferir_instrucoes(self):
        texto = self.erros.getvalue()
        self.assertIn(str(self.backup), texto)
        self.assertIn(str(self.desinstalador), texto)
        self.assertTrue(self.desinstalador.is_file())
        self.assertTrue((self.backup / "manifesto.json").exists())
        self.assertTrue(self.plasma.barra_viva)
        self.erros.seek(0)
        self.erros.truncate()

    def test_erro_mostra_as_notas(self):
        def falhar(_, comando):
            if comando[0] == "plasma-apply-colorscheme" or "stop" in comando:
                raise sistema.ComandoFalhou(comando[0])
        self.assertEqual(self.rodar("instalar", str(self.casa), falhar=falhar), 1)
        self.assertIn(str(self.desinstalador), self.erros.getvalue())

    def test_interrupcao_sai_com_130(self):
        def interromper(_, comando):
            if comando[0] == "plasma-apply-colorscheme":
                raise KeyboardInterrupt
        self.assertEqual(self.rodar("instalar", str(self.casa), falhar=interromper), 130)
        self.assertEqual(foto(self.casa), self.antes)

    def test_uso_errado(self):
        for argumentos in ([], ["instalar"], ["apagar", str(self.casa)]):
            self.assertEqual(self.rodar(*argumentos), 2)
        self.conferir_intacta()

    def test_executar_comando(self):
        self.assertEqual(sistema.executar_comando(["printf", "%s", "a b"]), "a b")
        with self.assertRaisesRegex(sistema.ComandoFalhou, "motivo"):
            sistema.executar_comando(["sh", "-c", "echo motivo >&2; exit 3"])
        with self.assertRaisesRegex(sistema.ComandoFalhou, "nao-existe"):
            sistema.executar_comando(["programa-que-nao-existe"])

    def test_programas_fora_da_path(self):
        """plasma-changeicons lives in /usr/libexec, which isn't in the PATH."""
        self.assertEqual(sistema.PROGRAMAS_DO_PLASMA, "/usr/libexec")
        pasta = self.casa.parent / "libexec"
        pasta.mkdir()
        (pasta / "so-do-plasma").write_text("#!/bin/sh\necho $1\n")
        (pasta / "so-do-plasma").chmod(0o755)
        with mock.patch.object(sistema, "PROGRAMAS_DO_PLASMA", str(pasta)):
            self.assertEqual(sistema.executar_comando(["so-do-plasma", "oi"]), "oi\n")

    def test_scripts(self):
        """Only read, never executed: they act on the real session."""
        for nome, acao in (("install.sh", "instalar"), ("uninstall.sh", "desinstalar")):
            with self.subTest(nome):
                caminho = RAIZ / nome
                self.assertTrue(os.access(caminho, os.X_OK))
                subprocess.run(["bash", "-n", str(caminho)], check=True)
                texto = caminho.read_text()
                self.assertIn("set -euo pipefail", texto)
                self.assertIn(f'exec python3 -m gratia.sistema {acao} "$HOME"', texto)
                self.assertEqual("python3 gerar.py" in texto, nome == "install.sh")


class TestePacote(ComCasa):
    def setUp(self):
        super().setUp()
        self.pacote = self.build / "plasma/look-and-feel/gratiaplena"

    def test_metadata(self):
        dados = json.loads((self.pacote / "metadata.json").read_text())
        self.assertEqual(dados["KPackageStructure"], "Plasma/LookAndFeel")
        self.assertEqual(dados["KPlugin"]["Id"], "gratiaplena")
        self.assertEqual(dados["KPlugin"]["Name"], "Gratia Plena")

    def test_defaults(self):
        self.assertEqual(self.ler_defaults(), {
            ("kdeglobals", "KDE", "widgetStyle"): "Breeze",
            ("kdeglobals", "General", "ColorScheme"): "GratiaPlena",
            ("kdeglobals", "Icons", "Theme"): "GratiaPlena",
            ("plasmarc", "Theme", "name"): "gratiaplena",
            ("kcminputrc", "Mouse", "cursorTheme"): "breeze_cursors",
            ("kwinrc", "org.kde.kdecoration2", "library"): "org.kde.kwin.aurorae.v2",
            ("kwinrc", "org.kde.kdecoration2", "theme"): "__aurorae__svg__GratiaPlena",
        })
        # the splash screen is the user's
        self.assertNotIn("KSplash", (self.pacote / "contents/defaults").read_text())

    def ler_defaults(self):
        leitor = configparser.RawConfigParser(
            delimiters="=", strict=True)
        leitor.optionxform = str
        leitor.SECTCRE = re.compile(r"\[(?P<header>.+)\]$")
        leitor.read(self.pacote / "contents/defaults")
        return {(*secao.split("]["), chave): valor
                for secao in leitor.sections() for chave, valor in leitor[secao].items()}

    def test_nomes_batem_com_o_que_foi_gerado(self):
        valores = self.ler_defaults()
        icones_do_tema = valores["kdeglobals", "Icons", "Theme"]
        self.assertTrue((self.build / f"icons/{icones_do_tema}/index.theme").is_file())
        esquema = valores["kdeglobals", "General", "ColorScheme"]
        self.assertTrue((self.build / f"color-schemes/{esquema}.colors").is_file())
        estilo = valores["plasmarc", "Theme", "name"]
        self.assertTrue((self.build / f"plasma/desktoptheme/{estilo}").is_dir())
        janela = valores["kwinrc", "org.kde.kdecoration2", "theme"]
        nome = janela.removeprefix("__aurorae__svg__")
        self.assertTrue((self.build / f"aurorae/themes/{nome}/{nome}rc").is_file())

    def test_previa_tem_600_px(self):
        dados = (self.pacote / "contents/previews/preview.png").read_bytes()
        self.assertEqual(dados[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", dados[16:24]), (600, 338))

    def test_gerar_devolve_o_pacote(self):
        destino = self.casa.parent / "outro destino"
        self.assertEqual(tema_global.gerar(paleta.carregar(), destino),
                         destino / "plasma/look-and-feel/gratiaplena")


# Mimics what Plasma 6.8 does with the panel: the saved order only includes a new widget after
# the next save, and "index" never takes a widget to the last position.
API_FALSA = """
const [arquivo, local, tipos, remocaoTardia] = JSON.parse(ARGUMENTO);
const escritas = [], impresso = [];
let proximo = 900;
function barra(location, lista) {
    let vivos = [], salva = [];
    const salvar = () => { salva = vivos.map(w => w.id); };
    function widget(tipo) {
        const w = {id: proximo++, type: tipo, config: {}, currentConfigGroup: []};
        w.writeConfig = (chave, valor) => {
            escritas.push("config");
            w.config[w.currentConfigGroup.join("/") + "/" + chave] = valor;
        };
        w.remove = () => {
            escritas.push("remove");
            const tirar = () => { vivos = vivos.filter(o => o !== w); salvar(); };
            remocaoTardia ? pendentes.push(tirar) : tirar();
        };
        Object.defineProperty(w, "index", {
            get: () => salva.indexOf(w.id),
            set: n => {
                escritas.push("index");
                const ordem = salva.filter(id => id !== w.id);
                const lugar = Math.min(Math.max(n, 0), ordem.length - 1);
                if (lugar < 0) throw new Error("insert(-1) derruba o Plasma");
                ordem.splice(lugar, 0, w.id);
                vivos.sort((a, b) => (ordem.indexOf(a.id) + 1 || 999)
                                   - (ordem.indexOf(b.id) + 1 || 999));
                salvar();
            }});
        return w;
    }
    const pendentes = [];
    vivos = lista.map(widget);
    salvar();
    const p = {widgets: tipo => vivos.filter(w => !tipo || w.type === tipo),
               addWidget: tipo => {
                   if (!p.criado) escritas.push("add");
                   const w = widget(tipo);
                   vivos.push(w);
                   pendentes.push(salvar);
                   return w;
               },
               fim: () => { pendentes.splice(0).forEach(f => f()); }};
    const valores = {location, height: 50, lengthMode: "fill", floating: false,
                     alignment: "left", opacity: "adaptive",
                     hiding: "autohide"};
    for (const nome in valores)
        Object.defineProperty(p, nome, {
            enumerable: true, get: () => valores[nome],
            set: v => { if (!p.criado) escritas.push(nome); valores[nome] = v; }});
    p.estado = () => ({...valores, widgets: vivos.map(w => [w.type, w.config])});
    return p;
}
const topo = barra("top", ["org.kde.plasma.pager"]);
const alvo = barra(local, tipos);
const criados = [];
function Panel() {
    const p = barra("floating", []);
    p.criado = true;
    criados.push(p);
    return p;
}
const codigo = new TextDecoder().decode(
    imports.gi.GLib.file_get_contents(arquivo)[1]);
const rodadas = [];
for (let i = 0; i < 2; i++) {
    escritas.length = 0;
    new Function("panels", "print", "Panel", codigo)(
        () => [topo, alvo, ...criados], t => impresso.push(t), Panel);
    criados.forEach(p => p.fim());
    alvo.fim();
    rodadas.push({alvo: alvo.estado(), topo: topo.estado(),
                  criados: criados.map(p => p.estado()), impresso: [...impresso],
                  escritas: [...escritas]});
}
print(JSON.stringify(rodadas));
"""

HOJE = ["kickoff", "pager", "icontasks", "marginsseparator", "systemtray",
        "digitalclock", "showdesktop"]
ORDEM = ["menu", "icontasks", "systemtray", "relogio", "showdesktop"]


class TesteBarra(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pasta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(pasta.cleanup)
        destino = Path(pasta.name)
        tema_global.gerar(paleta.carregar(), destino)
        cls.arquivo = destino / "barra.js"
        cls.texto = cls.arquivo.read_text(encoding="utf-8")

    def rodar(self, tipos, local="bottom", remocao_tardia=False):
        """Runs twice on the same panel and returns what it looked like after each one."""
        if not shutil.which("gjs"):
            self.skipTest("sem gjs para executar o script")
        argumento = json.dumps([str(self.arquivo), local,
                                [f"org.kde.plasma.{t}" for t in tipos], remocao_tardia])
        codigo = API_FALSA.replace("ARGUMENTO", json.dumps(argumento), 1)
        fim = subprocess.run(["gjs", "-c", codigo], capture_output=True, text=True)
        self.assertEqual((fim.returncode, fim.stderr), (0, ""))
        return json.loads(fim.stdout)

    def tipos(self, rodada):
        return [t.removeprefix("org.kde.plasma.").removeprefix("gratiaplena.")
                for t, _ in rodada["alvo"]["widgets"]]

    def test_barra_usa_tipos_e_nao_ids(self):
        for numero in range(351, 373):
            self.assertNotIn(str(numero), self.texto)

    def test_barra_sai_sem_mudar_se_nao_achar(self):
        aviso = self.texto.index("SEM_BARRA")
        for escrita in ("addWidget", "writeConfig", ".remove(", ".index =",
                        ".height =", ".floating =", ".lengthMode ="):
            self.assertGreater(self.texto.index(escrita), aviso, escrita)
        for rodada in self.rodar(HOJE, local="left"):
            self.assertEqual(rodada["escritas"], [])
            self.assertEqual(self.tipos(rodada), HOJE)
        self.assertEqual(rodada["impresso"], ["SEM_BARRA"] * 2)

    def test_nao_toca_na_ocultacao(self):
        """On the bottom panel; the player's panel is ours and is born hidden."""
        texto = (paleta.RAIZ / "tema" / "barra.js").read_text(encoding="utf-8")
        self.assertNotIn("hiding", texto)

    def test_barra_de_hoje(self):
        for tardia in (False, True):
            with self.subTest(remocao_tardia=tardia):
                rodada = self.rodar(HOJE, remocao_tardia=tardia)[0]
                self.assertEqual(self.tipos(rodada), ORDEM)
                alvo = rodada["alvo"]
                self.assertEqual(
                    (alvo["height"], alvo["lengthMode"], alvo["alignment"], alvo["floating"],
                     alvo["opacity"], alvo["hiding"]),
                    (48, "fit", "center", True, "translucent", "autohide"))
                self.assertEqual(rodada["impresso"], [])
                self.assertEqual(self.tipos({"alvo": rodada["topo"]}), ["pager"])
                config = dict(alvo["widgets"])
                # the favorites from Plasma's menu, which was the first widget
                cliente = config["gratiaplena.menu"]["General/cliente"]
                self.assertRegex(cliente, r"^org\.kde\.plasma\.kickoff\.favorites\.instance-\d+$")
                self.assertEqual(config["org.kde.plasma.showdesktop"],
                                 {"General/icon": "gratia-plena-area"})
                for intocado in ("icontasks", "systemtray"):
                    self.assertEqual(config[f"org.kde.plasma.{intocado}"], {})

    def test_painel_do_player_nasce_uma_vez_so(self):
        for rodada in self.rodar(HOJE):
            painel, = rodada["criados"]
            self.assertEqual([tipo for tipo, _ in painel["widgets"]], ["gratiaplena.player"])
            self.assertEqual(
                (painel["location"], painel["lengthMode"], painel["alignment"],
                 painel["floating"], painel["opacity"], painel["hiding"]),
                ("top", "fit", "center", True, "translucent", "autohide"))

    def test_rodar_de_novo_nao_muda_a_ordem(self):
        primeira, segunda = self.rodar(HOJE)
        self.assertEqual(self.tipos(segunda), ORDEM)
        for escrita in ("index", "remove"):
            self.assertIn(escrita, primeira["escritas"])
            self.assertNotIn(escrita, segunda["escritas"])

    def test_nao_devolve_o_que_o_usuario_tirou(self):
        casos = {
            ("kickoff", "icontasks"): ["menu", "icontasks", "showdesktop"],
            ("icontasks", "digitalclock"): ["icontasks", "relogio", "showdesktop"],
            ("kickoff",): ["menu", "showdesktop"],
            (): [],
        }
        for tipos, esperado in casos.items():
            for tardia in (False, True):
                with self.subTest(tipos=tipos, remocao_tardia=tardia):
                    rodada = self.rodar(tipos, remocao_tardia=tardia)[1]
                    self.assertEqual(self.tipos(rodada), esperado)

    def test_widgets_do_usuario_ficam(self):
        tipos = ["weather", *HOJE, "notes"]
        self.assertEqual(self.tipos(self.rodar(tipos)[1]), [
            "menu", "icontasks", "weather", "notes", "systemtray", "relogio",
            "showdesktop"])

    def test_barra_da_entrega_1(self):
        antiga = ["panelspacer", "kickoff", "icontasks", "panelspacer", "systemtray",
                  "digitalclock"]
        for tardia in (False, True):
            with self.subTest(remocao_tardia=tardia):
                primeira, segunda = self.rodar(antiga, remocao_tardia=tardia)
                self.assertEqual(self.tipos(primeira), ORDEM)
                self.assertEqual(self.tipos(segunda), ORDEM)
                self.assertNotIn("add", segunda["escritas"])


if __name__ == "__main__":
    unittest.main()
