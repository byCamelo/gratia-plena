"""Updating an installed theme: what changes, what's respected and the rollback if it fails.
(In the comments, "entrega 1" and "entrega 2" are the theme's first and second versions.)
"""

import _strptime  # noqa: F401  (strptime loads it late, and here the clock may be a fake one)
import contextlib
import hashlib
import json
import os
import shutil
import signal
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from gratia import atualizar, icones, movimento, sistema
from testes import test_instalar
from testes.test_instalar import (BARRA, PLASMASHELL, ComCasa, ErroDeTeste, PlasmaFalso,
                                  foto, gravar_ini, ler_ini, sinalizar)

ORIGINAIS = {"slidingpopups", *movimento.SUBSTITUIDOS}
NOVOS = {"slidingpopups", movimento.ID}
# what entrega 1 didn't have
SO_DA_2 = ("icons/GratiaPlena/", "kwin/", "applications/", "plasma/wallpapers/")
PLUGINS = ("kwinrc", ["Plugins"])
FATOR = ("kdeglobals", ["KDE"], "AnimationDurationFactor")
ICONES = ("kdeglobals", ["Icons"], "Theme")
BLOQUEIO = ("kscreenlockerrc", ["Greeter"], "WallpaperPlugin")


def foto_completa(casa):
    """With the backup, the record and the uninstaller."""
    return foto(casa, com_a_guarda=True)


class ComEntrega1(ComCasa):
    """A home the way entrega 1 left it, with the record and uninstaller from back then."""

    def setUp(self):
        super().setUp()
        self.config = self.casa / ".config"
        self.gravar(*FATOR, "0.75")
        (self.config / "ksplashrc").write_text("[KSplash]\nTheme=a2n.kuro\n")
        self.antes = foto(self.casa)
        sistema.fazer_backup(self.casa)

        (self.config / "kdedefaults").mkdir()
        (self.config / "kdedefaults/kdeglobals").write_text("[Icons]\nTheme=breeze-dark\n")
        (self.config / "kdedefaults/ksplashrc").write_text(
            "[KSplash]\nTheme=org.kde.breeze.desktop\n")
        self.gravar("kdeglobals", ["KDE"], "LookAndFeelPackage", "gratiaplena")
        self.gravar("kwinrc", ["org.kde.kdecoration2"], "library", "org.kde.kwin.aurorae.v2")
        (self.casa / BARRA).write_text("a barra que o usuário arrumou\n")
        self.sexta = f"file://{self.dados}/wallpapers/GratiaPlena/sexta.jpg"

        arquivos = [p.relative_to(self.build).as_posix()
                    for p in self.build.rglob("*") if p.is_file()]
        arquivos = sorted(rel for rel in arquivos
                          if rel != "barra.js" and not rel.startswith(SO_DA_2))
        pastas = sorted({pai.as_posix() for rel in arquivos
                         for pai in list(Path(rel).parents)[:-1]
                         if not (self.dados / pai).exists()})
        for rel in arquivos:
            (self.dados / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.build / rel, self.dados / rel)
        (self.dados / "color-schemes/GratiaPlena.colors").write_text("cores da entrega 1")
        (self.guarda / "instalados.json").write_text(
            json.dumps({"arquivos": arquivos, "pastas": pastas}))
        (self.guarda / "gratia").mkdir()
        (self.guarda / "gratia/sistema.py").write_text("código da entrega 1")
        self.desinstalador.write_text("desinstalador da entrega 1")

        self.plasma = PlasmaFalso(self.casa, areas=[["org.kde.image", self.sexta]])
        self.entrega1 = foto_completa(self.casa)

    def gravar(self, arquivo, grupos, chave, valor):
        gravar_ini(self.casa / ".config" / arquivo, grupos, chave, valor)

    def valor(self, arquivo, grupos, chave):
        return ler_ini(self.casa / ".config" / arquivo, grupos, chave)

    def efeitos_gravados(self):
        nomes = [movimento.ID, *movimento.SUBSTITUIDOS]
        return [self.valor(*PLUGINS, f"{nome}Enabled") for nome in nomes]

    def rodar(self, acao, areas=None, **opcoes):
        """The same session goes on: desktops and loaded effects."""
        anterior = self.plasma
        self.plasma = PlasmaFalso(self.casa, areas=areas or anterior.areas, **opcoes)
        self.plasma.efeitos = anterior.efeitos
        acao(self.plasma)

    def atualizar(self, **opcoes):
        self.rodar(lambda plasma: sistema.instalar(
            self.casa, self.build, plasma, esperar=self.pausas.append), **opcoes)

    def desinstalar(self, **opcoes):
        self.rodar(lambda plasma: sistema.desinstalar(
            self.casa, plasma, esperar=self.pausas.append), **opcoes)

    def registro(self):
        return json.loads((self.guarda / "instalados.json").read_text())

    def copias(self):
        return sorted(self.guarda.glob("antes-de-atualizar-*"))

    def recomecar(self):
        """Another home with entrega 1, without going through the code under test."""
        self.setUp()

    def limpar_mensagens(self):
        for fluxo in (self.saida, self.erros):
            fluxo.seek(0)
            fluxo.truncate()


class TesteAtualizar(ComEntrega1):
    def test_atualizar_da_v1_nao_refaz_a_barra_nem_fontes(self):
        self.atualizar()
        def gravou(arquivo, *resto):
            return ["kwriteconfig6", "--file", arquivo, *resto]
        def efeito(acao, nome):
            return ["qdbus-qt6", "org.kde.KWin", "/Effects",
                    f"org.kde.kwin.Effects.{acao}", nome]
        plugins = ("--group", "Plugins", "--key")
        # everything the update runs, in order
        self.assertEqual(self.plasma.comandos, [
            gravou("kdeglobals", "--group", "KDE", "--key", "AnimationDurationFactor",
                   "1.25"),
            gravou("kwinrc", "--group", "Effect-slidingpopups", "--key", "SlideInTime",
                   "260"),
            gravou("systemsettingsrc", "--group", "KDE", "--key", "widgetStyle", "Union"),
            gravou("systemsettingsrc", "--group", "KDE", "--key", "unionStyle", "gratiaplena"),
            gravou("kscreenlockerrc", "--group", "Greeter", "--key", "WallpaperPlugin",
                   "gratiaplena"),
            gravou("kscreenlockerrc", "--group", "Greeter", "--group", "Wallpaper",
                   "--group", "gratiaplena", "--group", "General", "--key", "Relogio",
                   "true"),
            gravou("kscreenlockerrc", "--group", "Greeter", "--group", "LnF",
                   "--group", "General", "--key", "alwaysShowClock", "false"),
            ["plasma-changeicons", "GratiaPlena"],
            sistema.RECARREGAR_KWIN,
            gravou("kwinrc", *plugins, "gratiaplena_movimentoEnabled", "true"),
            efeito("loadEffect", "gratiaplena_movimento"),
            ["qdbus-qt6", "org.kde.KWin", "/Effects",
             "org.kde.kwin.Effects.loadedEffects"],
            *(gravou("kwinrc", *plugins, f"{nome}Enabled", "false")
              for nome in ("fadingpopups", "scale", "squash", "maximize")),
            *(efeito("unloadEffect", nome)
              for nome in ("fadingpopups", "scale", "squash", "maximize")),
            efeito("reconfigureEffect", "slidingpopups"),
            ["qdbus-qt6", "org.kde.plasmashell", "/PlasmaShell",
             "org.kde.PlasmaShell.evaluateScript", atualizar.TROCAR_PAPEL],
            ["systemctl", "--user", "reset-failed", PLASMASHELL],
            ["systemctl", "--user", "restart", PLASMASHELL],
        ])
        self.assertIn("Gratia Plena atualizado", self.saida.getvalue())
        self.assertIn("ícones", self.saida.getvalue())
        self.assertEqual(self.erros.getvalue(), "")

    def test_registro_da_versao_2(self):
        self.atualizar()
        registro = self.registro()
        self.assertEqual(registro["versao"], 2)
        self.assertIsNone(registro["atualizando"])
        self.assertFalse(registro["incompleta"])
        self.assertEqual(registro["valores"], {
            "kdeglobals [Icons] Theme": "GratiaPlena",
            "kdeglobals [KDE] AnimationDurationFactor": "1.25",
            "kwinrc [Effect-slidingpopups] SlideInTime": "260",
            "kwinrc [Plugins] gratiaplena_movimentoEnabled": "true",
            **{f"kwinrc [Plugins] {nome}Enabled": "false"
               for nome in movimento.SUBSTITUIDOS},
            "systemsettingsrc [KDE] widgetStyle": "Union",
            "systemsettingsrc [KDE] unionStyle": "gratiaplena",
            "kscreenlockerrc [Greeter] WallpaperPlugin": "gratiaplena",
            "kscreenlockerrc [Greeter][LnF][General] alwaysShowClock": "false",
            "kscreenlockerrc [Greeter][Wallpaper][gratiaplena][General] Relogio": "true",
        })

    def test_arquivos_novos_e_trocados(self):
        self.atualizar()
        for origem in self.build.rglob("*"):
            if origem.is_file() and origem.name != "barra.js":
                rel = origem.relative_to(self.build)
                self.assertEqual((self.dados / rel).read_bytes(), origem.read_bytes(), rel)
        self.assertTrue((self.guarda / "gratia/atualizar.py").is_file())

    def test_primeiro_backup_intacto_e_desinstalar_volta_ao_dracula(self):
        primeiro = foto(self.backup)
        self.atualizar()
        self.assertEqual(foto(self.backup), primeiro)
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)
        self.assertFalse((self.config / "kscreenlockerrc").exists())
        self.assertEqual(self.plasma.efeitos, ORIGINAIS)
        arquivado, = self.arquivados()
        self.assertEqual(foto(arquivado), primeiro)

    def test_desinstalar_liga_so_os_efeitos_da_configuracao_antiga(self):
        for rel in (self.config / "kwinrc", self.backup):  # redoes the backup with a different kwinrc
            shutil.rmtree(rel) if rel.is_dir() else rel.unlink()
        self.gravar(*PLUGINS, "scaleEnabled", "false")
        sistema.fazer_backup(self.casa)
        self.plasma.efeitos -= {"scale"}
        self.atualizar()
        self.assertEqual(self.plasma.efeitos, NOVOS)
        self.desinstalar()
        self.assertEqual(self.plasma.efeitos, ORIGINAIS - {"scale"})

    def test_guarda_o_que_havia_antes(self):
        antes = {p.relative_to(self.config).as_posix(): p.read_bytes()
                 for p in self.config.rglob("*") if p.is_file()}
        del antes["outro-programa"]  # not one of the backup's items
        self.atualizar()
        copia, = self.copias()
        self.assertRegex(copia.name, r"^antes-de-atualizar-\d{8}-\d{6}$")
        self.assertIn(str(copia), self.saida.getvalue())
        config = copia / "arquivos/.config"
        self.assertEqual({p.relative_to(config).as_posix(): p.read_bytes()
                          for p in config.rglob("*") if p.is_file()}, antes)
        tema = copia / "anterior/tema"
        self.assertEqual([p.name for p in tema.rglob("*") if p.is_file()],
                         ["GratiaPlena.colors"])  # only what was replaced
        self.assertEqual((tema / "color-schemes/GratiaPlena.colors").read_text(),
                         "cores da entrega 1")

    def test_abertura_nao_e_tocada(self):
        for rel in ("ksplashrc", "kdedefaults/ksplashrc"):
            (self.config / rel).chmod(0o600)
        antes = [(self.config / rel).stat().st_ino
                 for rel in ("ksplashrc", "kdedefaults/ksplashrc")]
        self.atualizar()
        self.assertEqual([(self.config / rel).stat().st_ino
                          for rel in ("ksplashrc", "kdedefaults/ksplashrc")], antes)
        self.assertEqual((self.config / "ksplashrc").read_text(),
                         "[KSplash]\nTheme=a2n.kuro\n")
        self.assertFalse(any("ksplash" in parte.lower()
                             for comando in self.plasma.comandos for parte in comando))

    def test_barra_reinicia_no_fim(self):
        """Pinned icons only change this way. Just once, with everything already written."""
        self.atualizar()
        partidas = [n for n, c in enumerate(self.plasma.comandos)
                    if c[0] == "systemctl" and c[2] in ("start", "restart")]
        self.assertEqual(partidas, [len(self.plasma.comandos) - 1])

    def test_barra_que_nao_volta_nao_desfaz(self):
        with self.assertRaises(sistema.BarraNaoVoltou):
            self.atualizar(falhar=lambda _, c: "restart" in c)
        self.assertEqual(self.registro()["versao"], 2)
        self.assertIn("Gratia Plena atualizado", self.saida.getvalue())

    def test_instalacao_nova_aplica_as_duas_entregas(self):
        self.desinstalar()
        self.atualizar(areas=[["org.kde.image", "file:///minha.jpg"], ["org.kde.color", ""]])
        self.assertTrue(self.plasma.usou("plasma-apply-lookandfeel"))
        self.assertTrue(self.plasma.usou("plasma-apply-wallpaperimage"))
        self.assertEqual([area[0] for area in self.plasma.areas], ["gratiaplena"] * 2)
        self.assertEqual(self.valor(*ICONES), "GratiaPlena")
        self.assertEqual(self.valor(*FATOR), "1.25")
        self.assertEqual(self.valor(*BLOQUEIO), "gratiaplena")
        self.assertEqual(self.efeitos_gravados(), ["true", *["false"] * 4])
        self.assertEqual(self.plasma.efeitos, NOVOS)
        self.assertEqual(self.registro()["versao"], 2)
        self.assertNotIn("papel de parede que você escolheu", self.saida.getvalue())
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)
        self.assertEqual(self.plasma.efeitos, ORIGINAIS)


class TestePapelDeParede(ComEntrega1):
    def test_wallpaper_nosso_e_trocado_pelo_plugin(self):
        self.atualizar()
        self.assertEqual(self.plasma.areas, [["gratiaplena", self.sexta]])
        self.assertIn("papel de parede", self.saida.getvalue())
        self.assertNotIn("Mantive", self.saida.getvalue())

    def test_wallpaper_do_usuario_e_respeitado(self):
        minhas = [["org.kde.image", "file:///fotos/a.jpg"], ["org.kde.color", ""],
                  ["org.kde.slideshow", self.sexta]]
        self.atualizar(areas=[["org.kde.image", self.sexta], *map(list, minhas)])
        self.assertEqual(self.plasma.areas, [["gratiaplena", self.sexta], *minhas])
        aviso = "Mantive o papel de parede que você escolheu. Para usar o do tema"
        self.assertEqual(self.saida.getvalue().count(aviso), 1)
        self.assertFalse(self.plasma.usou("plasma-apply-wallpaperimage"))

    def test_voltar_a_imagem_depois_da_entrega_2_e_respeitado(self):
        self.atualizar()
        (self.dados / "color-schemes/GratiaPlena.colors").write_text("velho")
        self.atualizar(areas=[["org.kde.image", self.sexta]])
        self.assertEqual(self.plasma.areas, [["org.kde.image", self.sexta]])

    def test_plasma_que_ainda_esta_abrindo(self):
        """No desktops means it's still too early, not that we're done."""
        self.atualizar(areas_tardam=3)
        self.assertEqual(len(self.pausas), 3)
        self.assertEqual(self.saida.getvalue().count("Esperando até meio minuto"), 1)
        self.assertIn("O Plasma ainda está abrindo", self.saida.getvalue())
        self.assertEqual(self.plasma.areas, [["gratiaplena", self.sexta]])
        self.assertTrue(self.registro()["papel"])
        self.assertEqual(self.erros.getvalue(), "")

    def conferir_pendente(self, motivo):
        """The rest worked, there's a single warning, and the next run finishes the job."""
        registro = self.registro()
        self.assertEqual((registro["versao"], registro["papel"]), (2, False))
        self.assertEqual(self.efeitos_gravados(), ["true", *["false"] * 4])
        self.assertEqual(self.erros.getvalue().count("Aviso"), 1)
        self.assertIn(motivo, self.erros.getvalue())
        self.assertIn("./install.sh de novo", self.erros.getvalue())
        self.assertNotIn("papel de parede", self.saida.getvalue())
        self.limpar_mensagens()
        self.atualizar(areas=[["org.kde.image", self.sexta]])
        self.assertEqual(self.plasma.areas, [["gratiaplena", self.sexta]])
        self.assertIn("O que mudou: papel de parede", self.saida.getvalue())
        self.assertEqual(self.erros.getvalue(), "")
        self.assertTrue(self.registro()["papel"])
        self.atualizar()
        self.assertEqual(self.plasma.comandos, [])

    def test_plasma_que_nao_abre_a_tempo(self):
        self.atualizar(areas_tardam=10**6)
        self.assertTrue(20 < sum(self.pausas) <= 30)
        self.conferir_pendente("ainda estava abrindo")

    def test_troca_que_nao_foi_salva(self):
        self.atualizar(salva_areas=False)
        self.conferir_pendente("não salvou")

    def test_so_uma_das_areas_foi_salva(self):
        salvar = PlasmaFalso.__call__

        def perder_uma(plasma, comando):
            resposta = salvar(plasma, comando)
            if "restart" in comando:
                gravar_ini(self.casa / BARRA, ["Containments", "351"], "wallpaperplugin",
                           "org.kde.image")
            return resposta

        with mock.patch.object(PlasmaFalso, "__call__", perder_uma):
            self.atualizar(areas=[["org.kde.image", self.sexta] for _ in range(2)])
        self.assertFalse(self.registro()["papel"])
        self.assertIn("não salvou", self.erros.getvalue())

    def test_queda_antes_do_reinicio(self):
        """The swap was only in Plasma's memory, and entrega 2 already in the record."""
        with mock.patch.object(sistema, "_ligar_barra", side_effect=ErroDeTeste), \
                self.assertRaises(ErroDeTeste):
            self.atualizar()
        self.assertEqual((self.registro()["versao"], self.registro()["papel"]), (2, False))
        self.atualizar(areas=[["org.kde.image", self.sexta]])
        self.assertEqual(self.plasma.areas, [["gratiaplena", self.sexta]])
        self.assertTrue(self.registro()["papel"])

    def test_instalacao_nova_com_o_plasma_abrindo(self):
        self.desinstalar()
        self.limpar_mensagens()
        self.atualizar(areas_tardam=10**6)
        self.assertIn("Gratia Plena aplicado", self.saida.getvalue())
        self.assertIn("ainda estava abrindo", self.erros.getvalue())
        self.assertFalse(self.registro()["papel"])
        self.atualizar()
        self.assertEqual(self.plasma.areas[0][0], "gratiaplena")
        self.assertTrue(self.registro()["papel"])

    def test_script_no_plasma(self):
        if not shutil.which("gjs"):
            self.skipTest("sem gjs para executar o script")
        areas = [["org.kde.image", self.sexta], ["org.kde.image", "file:///a/sexta.jpg"],
                 ["org.kde.color", self.sexta], ["gratiaplena", self.sexta],
                 ["org.kde.image", None]]
        codigo = """
const lidos = [];
const areas = AREAS.map(([plugin, imagem], n) => ({
    id: 350 + n, wallpaperPlugin: plugin, currentConfigGroup: [],
    readConfig(chave, padrao) {
        lidos.push([...this.currentConfigGroup, chave].join("/"));
        return imagem === null ? padrao : imagem;
    }}));
const saida = [];
new Function("desktops", "print", SCRIPT)(() => areas, t => saida.push(t));
print(JSON.stringify([areas.map(a => a.wallpaperPlugin), saida.map(JSON.parse),
                      [...new Set(lidos)]]));
""".replace("AREAS", json.dumps(areas)).replace("SCRIPT", json.dumps(atualizar.TROCAR_PAPEL))
        fim = subprocess.run(["gjs", "-c", codigo], capture_output=True, text=True)
        self.assertEqual((fim.returncode, fim.stderr), (0, ""))
        self.assertEqual(json.loads(fim.stdout), [
            ["gratiaplena", "org.kde.image", "org.kde.color", "gratiaplena",
             "org.kde.image"],
            [{"trocadas": [350], "nossas": [353], "mantidas": [351, 352, 354]}],
            ["Wallpaper/org.kde.image/General/Image"]])


class TesteEscolhasDoUsuario(ComEntrega1):
    def test_movimento_config_aplicada(self):
        self.atualizar()
        for arquivo, grupos, chave, valor in movimento.CONFIG:
            self.assertEqual(self.valor(arquivo, grupos, chave), valor, chave)

    def test_fator_mudado_pelo_usuario_e_respeitado(self):
        self.gravar(*FATOR, "2")
        self.atualizar()
        self.assertEqual(self.valor(*FATOR), "2")
        self.assertIn("Mantive o que você já tinha mudado: velocidade das animações",
                      self.saida.getvalue())
        self.assertEqual(self.efeitos_gravados(), ["true", *["false"] * 4])
        # and it stays the user's from then on, even if it goes back to the pre-theme value
        self.gravar(*FATOR, "0.75")
        self.atualizar()
        self.assertEqual(self.valor(*FATOR), "0.75")

    def test_fator_que_ja_e_o_nosso_continua_do_usuario(self):
        """The case on my own machine: 1.25 was set by hand, before entrega 2."""
        self.gravar(*FATOR, "1.25")
        self.atualizar()
        self.assertEqual(self.valor(*FATOR), "1.25")
        self.assertNotIn("Mantive", self.saida.getvalue())
        self.assertIsNone(
            self.registro()["valores"]["kdeglobals [KDE] AnimationDurationFactor"])

    def test_icones_do_usuario(self):
        # even the pre-theme one: entrega 1 changed it, and the user brought it back
        for onde in ("kdeglobals", "kdedefaults/kdeglobals"):
            with self.subTest(onde):
                self.recomecar()
                self.gravar(onde, ["Icons"], "Theme", "candy-icons")
                self.atualizar()
                self.assertFalse(self.plasma.usou("plasma-changeicons"))
                self.assertEqual(self.valor(onde, ["Icons"], "Theme"), "candy-icons")
                self.assertIn("ícones", self.saida.getvalue().partition("Mantive")[2])

    def test_bloqueio_grava_so_o_previsto(self):
        self.assertEqual(sistema.CONFIG_BLOQUEIO, [
            ("kscreenlockerrc", ["Greeter"], "WallpaperPlugin", "gratiaplena"),
            ("kscreenlockerrc", ["Greeter", "LnF", "General"], "alwaysShowClock", "false"),
            ("kscreenlockerrc", ["Greeter", "Wallpaper", "gratiaplena", "General"],
             "Relogio", "true"),
        ])
        self.atualizar()
        self.assertEqual((self.config / "kscreenlockerrc").read_text(),
                         "[Greeter]\nWallpaperPlugin=gratiaplena\n"
                         "[Greeter][Wallpaper][gratiaplena][General]\nRelogio=true\n"
                         "[Greeter][LnF][General]\nalwaysShowClock=false\n")

    def test_bloqueio_do_usuario(self):
        imagem = ["Greeter", "Wallpaper", "org.kde.image", "General"]
        for nome, escolha in {
            "outro plugin": (*BLOQUEIO, "org.kde.color"),
            "outra imagem": ("kscreenlockerrc", imagem, "Image", "file:///minha.jpg"),
        }.items():
            with self.subTest(nome):
                self.recomecar()
                self.gravar(*escolha)
                antes = (self.config / "kscreenlockerrc").read_text()
                self.atualizar()
                self.assertEqual((self.config / "kscreenlockerrc").read_text(), antes)
                self.assertIn("tela de bloqueio",
                              self.saida.getvalue().partition("Mantive")[2])

    def test_outras_escolhas_do_bloqueio(self):
        relogio = ("kscreenlockerrc", ["Greeter", "LnF", "General"], "alwaysShowClock")
        self.gravar("kscreenlockerrc", ["Daemon"], "Timeout", "10")
        self.gravar(*relogio, "true")  # same as the default: doesn't count as a choice
        self.atualizar()
        self.assertEqual(self.valor("kscreenlockerrc", ["Daemon"], "Timeout"), "10")
        self.assertEqual(self.valor(*relogio), "false")
        self.gravar(*relogio, "true")  # now it does
        self.atualizar()
        self.assertEqual(self.valor(*relogio), "true")

    def test_lancador_do_spotify_do_usuario_nao_e_sobrescrito(self):
        lancador = self.dados / icones.LANCADOR
        lancador.parent.mkdir()
        lancador.write_text("meu")
        self.atualizar()
        self.assertEqual(lancador.read_text(), "meu")
        self.assertIn("Mantive o seu lançador do Spotify", self.saida.getvalue())
        self.assertEqual(self.plasma.efeitos, NOVOS)  # the rest was applied
        self.desinstalar()
        self.assertEqual(lancador.read_text(), "meu")

    def test_copia_o_lancador_do_spotify(self):
        self.atualizar()
        lancador = self.dados / icones.LANCADOR
        self.assertIn("Icon=com.spotify.Client", lancador.read_text())
        self.desinstalar()
        self.assertFalse(lancador.exists())

    def test_lancador_editado_depois(self):
        lancador = self.dados / icones.LANCADOR
        for acao in (self.atualizar, self.desinstalar):
            with self.subTest(acao.__name__):
                self.atualizar()
                lancador.write_text("editado")
                acao()
                self.assertEqual(lancador.read_text(), "editado")
                lancador.unlink()

    def test_lancador_do_snap_atualizado(self):
        """Ours, if unedited, follows Snap's."""
        self.atualizar()
        (self.copiar_build() / icones.LANCADOR).write_text("versão nova")
        self.atualizar()
        self.assertEqual((self.dados / icones.LANCADOR).read_text(), "versão nova")


class TesteEfeitos(ComEntrega1):
    def conferir_originais(self):
        self.assertEqual(self.efeitos_gravados(), ["false", None, None, None, None])
        self.assertEqual(self.plasma.efeitos, ORIGINAIS)
        self.assertEqual(self.registro()["versao"], 2)
        self.assertEqual(self.valor(*BLOQUEIO), "gratiaplena")  # the rest worked
        self.assertEqual(self.erros.getvalue().count("Aviso"), 1)
        self.assertIn("ficam os de antes", self.erros.getvalue())
        self.assertNotIn("efeitos das janelas", self.saida.getvalue())

    def test_kwin_que_recusa(self):
        self.atualizar(recusas_do_kwin=10**6)
        self.conferir_originais()
        self.assertTrue(20 < sum(self.pausas) <= 30)
        # next time it accepts
        self.limpar_mensagens()
        self.atualizar()
        self.assertEqual(self.efeitos_gravados(), ["true", *["false"] * 4])
        self.assertEqual(self.plasma.efeitos, NOVOS)
        self.assertIn("efeitos das janelas", self.saida.getvalue())

    def test_kwin_que_demora(self):
        self.atualizar(recusas_do_kwin=3)
        self.assertEqual(len(self.pausas), 3)
        self.assertEqual(self.saida.getvalue().count("Esperando até meio minuto"), 1)
        self.assertIn("O KWin ainda não achou", self.saida.getvalue())
        self.assertEqual(self.plasma.efeitos, NOVOS)
        self.assertEqual(self.erros.getvalue(), "")

    def test_chamadas_que_falham(self):
        for metodo in ("loadEffect", "loadedEffects"):
            with self.subTest(metodo):
                self.recomecar()
                self.atualizar(falhar=lambda _, c, m=metodo: c[-1].endswith(m)
                               or c[-2].endswith(m))
                self.conferir_originais()

    def test_ja_carregado(self):
        """loadEffect says false, but the effect is right there, running."""
        self.plasma.efeitos.add(movimento.ID)
        self.atualizar()
        self.assertEqual(self.pausas, [])
        self.assertEqual(self.plasma.efeitos, NOVOS)

    def test_originais_so_saem_depois_da_confirmacao(self):
        """At no point are the session or the config left without animations."""
        def conferir(_):
            self.assertTrue(movimento.ID in self.plasma.efeitos
                            or ORIGINAIS <= self.plasma.efeitos)
            if "false" in self.efeitos_gravados()[1:]:
                self.assertIn(movimento.ID, self.plasma.efeitos)
        self.atualizar(recusas_do_kwin=2, ao_chamar=conferir)
        self.desinstalar(ao_chamar=lambda _: self.assertTrue(
            movimento.ID in self.plasma.efeitos or ORIGINAIS <= self.plasma.efeitos))

    def test_original_que_nao_sai_so_avisa(self):
        self.atualizar(falhar=lambda _, c: "Effects.unloadEffect" in c[-2])
        self.assertEqual(self.registro()["versao"], 2)
        self.assertIn("até a próxima sessão", self.erros.getvalue())
        self.assertNotIn("Esperando", self.saida.getvalue())  # no waiting

    def test_efeitos_do_usuario(self):
        """The five go together: a mix would give two animations or none."""
        for chave, valor in (("scaleEnabled", "false"), ("squashEnabled", "false")):
            with self.subTest(chave):
                self.recomecar()
                self.gravar(*PLUGINS, chave, valor)
                antes = self.efeitos_gravados()
                self.atualizar()
                self.assertEqual(self.efeitos_gravados(), antes)
                self.assertFalse(any("Effects.loadEffect" in p for c in
                                     self.plasma.comandos for p in c))
                self.assertIn("efeitos das janelas",
                              self.saida.getvalue().partition("Mantive")[2])

    def test_ligado_a_mao_e_igual_ao_padrao(self):
        self.gravar(*PLUGINS, "scaleEnabled", "true")
        self.atualizar()
        self.assertEqual(self.efeitos_gravados(), ["true", *["false"] * 4])

    def test_efeitos_que_nao_voltam_ao_desinstalar_so_avisam(self):
        self.atualizar()
        self.limpar_mensagens()
        self.desinstalar(falhar=lambda _, c: "/Effects" in c)
        self.assertEqual(foto(self.casa), self.antes)
        self.assertEqual(self.erros.getvalue().count("Aviso"), 1)


class TesteDeNovo(ComEntrega1):
    """The installer with entrega 2 already installed."""

    def setUp(self):
        super().setUp()
        self.atualizar()
        self.limpar_mensagens()
        self.entrega2 = foto_completa(self.casa)

    def test_nada_a_fazer(self):
        self.atualizar()
        self.assertEqual(self.plasma.comandos, [])  # the panel doesn't even blink
        self.assertEqual(foto_completa(self.casa), self.entrega2)
        self.assertEqual(self.saida.getvalue(),
                         "O Gratia Plena já estava atualizado. Nada mudou\n")

    def test_depois_de_uma_instalacao_nova(self):
        self.desinstalar()
        self.atualizar()
        antes = foto(self.casa)
        self.atualizar()
        self.assertEqual(self.plasma.comandos, [])
        self.assertEqual(foto(self.casa), antes)

    def test_o_que_o_usuario_mudou_depois(self):
        self.gravar(*FATOR, "0.5")
        self.gravar(*ICONES, "candy-icons")
        self.gravar(*BLOQUEIO, "org.kde.color")
        self.gravar(*PLUGINS, f"{movimento.ID}Enabled", "false")
        self.gravar(*PLUGINS, "scaleEnabled", "true")
        antes = foto(self.casa)
        self.atualizar(areas=[["org.kde.image", "file:///minha.jpg"]])
        self.assertEqual(foto(self.casa), antes)
        self.assertEqual(self.plasma.comandos, [])
        self.assertIn("Mantive o que você já tinha mudado: ícones, efeitos das janelas, "
                      "velocidade das animações, tela de bloqueio", self.saida.getvalue())

    def test_so_arquivos_do_tema(self):
        (self.copiar_build() / "color-schemes/GratiaPlena.colors").write_text("novas")
        self.atualizar()
        self.assertEqual((self.dados / "color-schemes/GratiaPlena.colors").read_text(),
                         "novas")
        self.assertEqual([c[0] for c in self.plasma.comandos],
                         ["qdbus-qt6", "systemctl", "systemctl"])
        self.assertIn("O que mudou: 1 arquivo(s) do tema", self.saida.getvalue())

    def cores_novas(self, esquema="GratiaPlena"):
        """A new palette in the build, with this scheme in use."""
        self.gravar("kdeglobals", ["General"], "ColorScheme", esquema)
        (self.copiar_build() / "color-schemes/GratiaPlena.colors").write_text("novas")
        self.entrega2 = foto_completa(self.casa)

    APAGAR = ["kwriteconfig6", "--file", "kdeglobals", "--group", "General",
              "--key", "ColorScheme", ""]
    APLICAR = ["plasma-apply-colorscheme", "GratiaPlena"]

    def test_cores_novas_sao_aplicadas_de_novo(self):
        """kdeglobals has a copy of the colors, and replacing the file doesn't reach it."""
        self.cores_novas()
        self.atualizar()
        self.assertEqual(self.plasma.comandos[:2], [self.APAGAR, self.APLICAR])
        self.assertEqual(self.valor("kdeglobals", ["General"], "ColorScheme"), "GratiaPlena")
        self.assertEqual(self.valor("kdeglobals", ["General"], "ColorSchemeHash"),
                         hashlib.sha1(b"novas").hexdigest())
        self.assertIn("O que mudou: cores", self.saida.getvalue())
        antes = foto(self.casa)
        self.atualizar()
        self.assertEqual(self.plasma.comandos, [])
        self.assertEqual(foto(self.casa), antes)

    def test_cores_com_o_nome_so_nos_padroes(self):
        """This really happened: empty in kdeglobals, and the name only in kdedefaults."""
        self.cores_novas(esquema="")
        self.gravar("kdedefaults/kdeglobals", ["General"], "ColorScheme", "GratiaPlena")
        self.atualizar()
        self.assertIn(self.APLICAR, self.plasma.comandos)

    def test_cores_de_outro_esquema_ficam(self):
        self.cores_novas(esquema="BreezeDark")
        self.gravar("kdedefaults/kdeglobals", ["General"], "ColorScheme", "GratiaPlena")
        self.atualizar()
        self.assertFalse(self.plasma.usou("plasma-apply-colorscheme"))
        self.assertEqual(self.valor("kdeglobals", ["General"], "ColorScheme"), "BreezeDark")

    def test_cores_iguais_nao_sao_aplicadas(self):
        self.gravar("kdeglobals", ["General"], "ColorScheme", "GratiaPlena")
        (self.copiar_build() / "aurorae/themes/GratiaPlena/close.svg").write_text("novo")
        self.atualizar()
        self.assertFalse(self.plasma.usou("plasma-apply-colorscheme"))

    def test_cores_que_falham_voltam(self):
        self.cores_novas()
        with self.assertRaises(ErroDeTeste):
            self.atualizar(falhar=lambda _, c: c == self.APLICAR)
        self.assertEqual(foto_completa(self.casa), self.entrega2)
        self.assertIn(sistema.AVISAR_CORES, self.plasma.comandos)  # the apps already open

    def test_falha_volta_a_entrega_2(self):
        """Even with our effect on, and not the originals."""
        (self.copiar_build() / "color-schemes/GratiaPlena.colors").write_text("novas")
        with self.assertRaises(ErroDeTeste):
            self.atualizar(falhar=lambda _, c: c == sistema.RECARREGAR_KWIN
                           and "stop" not in str(self.plasma.comandos))
        self.assertEqual(foto_completa(self.casa), self.entrega2)
        self.assertEqual(self.plasma.efeitos, NOVOS)


class TesteArquivosQueSairam(ComEntrega1):
    """What the new version dropped leaves the computer, if it's still as we left it."""

    PASTA = "icons/GratiaPlena/places/64"  # from Breeze: ends up empty
    SOLTO = "aurorae/themes/GratiaPlena/close.svg"

    def setUp(self):
        super().setUp()
        self.atualizar()
        self.sairam = [f"{self.PASTA}/{p.name}" for p in (self.build / self.PASTA).iterdir()]
        self.sairam.append(self.SOLTO)
        self.copiar_build()
        for rel in self.sairam:
            (self.build / rel).unlink()
        self.limpar_mensagens()
        self.entrega2 = foto_completa(self.casa)

    def sem_somas(self):
        """The record as older versions wrote it: just the names."""
        registro = self.registro()
        registro.pop("somas", None)
        (self.guarda / "instalados.json").write_text(json.dumps(registro))

    def conferir_registro(self):
        """Everything it says is on disk, and nothing from the build is missing."""
        registro = self.registro()
        for rel in registro["arquivos"]:
            self.assertTrue((self.dados / rel).is_file(), rel)
        for rel in registro["pastas"]:
            self.assertTrue((self.dados / rel).is_dir(), rel)
        self.assertEqual(registro["arquivos"], sistema._arquivos_do_tema(self.build))

    def test_saem_com_as_pastas_vazias(self):
        for anterior in (False, True):
            with self.subTest(registro_anterior=anterior):
                self.recomecar()
                if anterior:
                    self.sem_somas()
                self.atualizar()
                for rel in self.sairam:
                    self.assertFalse((self.dados / rel).exists(), rel)
                self.assertFalse((self.dados / self.PASTA).exists())
                self.assertTrue((self.dados / self.PASTA).parent.is_dir())
                self.conferir_registro()
                self.assertIn(f"Saíram {len(self.sairam)} arquivo(s)", self.saida.getvalue())
                self.atualizar()
                self.assertEqual(self.plasma.comandos, [])
                self.desinstalar()
                self.assertEqual(foto(self.casa), self.antes)

    def test_editado_fica_e_passa_a_ser_do_usuario(self):
        for anterior in (False, True):
            with self.subTest(registro_anterior=anterior):
                self.recomecar()
                (self.dados / self.SOLTO).write_text("meu")
                if anterior:
                    self.sem_somas()
                    os.utime(self.dados / self.SOLTO, (1, 1))  # nowhere near an install
                self.atualizar()
                self.assertEqual((self.dados / self.SOLTO).read_text(), "meu")
                self.assertFalse((self.dados / self.PASTA).exists())
                self.conferir_registro()
                self.assertIn(str(self.dados / self.SOLTO), self.saida.getvalue())
                self.desinstalar()
                self.assertEqual((self.dados / self.SOLTO).read_text(), "meu")

    def test_link_no_lugar_fica(self):
        alvo = self.casa / "meu.svg"
        shutil.copyfile(self.dados / self.SOLTO, alvo)
        (self.dados / self.SOLTO).unlink()
        (self.dados / self.SOLTO).symlink_to(alvo)
        self.atualizar()
        self.assertTrue((self.dados / self.SOLTO).is_symlink())
        self.conferir_registro()

    def test_o_que_nao_esta_no_registro_fica(self):
        meu = self.dados / self.PASTA / "meu.svg"
        meu.write_text("meu")
        self.atualizar()
        self.assertEqual([p.name for p in meu.parent.iterdir()], ["meu.svg"])
        self.conferir_registro()

    def test_ja_apagado_so_sai_do_registro(self):
        (self.dados / self.SOLTO).unlink()
        self.atualizar()
        self.conferir_registro()

    def test_lancador_do_spotify(self):
        """Snap's Spotify was uninstalled: the launcher leaves, unless it was edited."""
        for editado in (False, True):
            with self.subTest(editado=editado):
                self.recomecar()
                (self.build / icones.LANCADOR).unlink()
                lancador = self.dados / icones.LANCADOR
                if editado:
                    lancador.write_text("editado")
                self.atualizar()
                self.assertEqual(lancador.exists(), editado)
                self.conferir_registro()

    def test_falha_devolve_o_que_saiu(self):
        for nome, erro in (("_firmar_pastas", OSError(28, "No space left on device")),
                           ("_concluir_registro", KeyboardInterrupt())):
            with self.subTest(nome):
                original, saiu = getattr(sistema, nome), []

                def trocada(*argumentos):
                    if not (self.dados / self.SOLTO).exists() and not saiu:
                        saiu.append(True)
                        raise erro
                    return original(*argumentos)

                with mock.patch.object(sistema, nome, trocada), \
                        self.assertRaises(type(erro)):
                    self.atualizar()
                self.assertTrue(saiu)
                self.assertEqual(foto_completa(self.casa), self.entrega2)
        self.atualizar()
        self.conferir_registro()

    def test_falha_ao_apagar_devolve_tudo(self):
        apagar, vez = Path.unlink, []

        def presa(caminho, **opcoes):
            if caminho == self.dados / self.sairam[0] and not vez:
                vez.append(True)
                raise PermissionError(13, "Permission denied")
            return apagar(caminho, **opcoes)

        with mock.patch.object(Path, "unlink", presa), self.assertRaises(PermissionError):
            self.atualizar()
        self.assertEqual(foto_completa(self.casa), self.entrega2)
        self.assertFalse(any("stop" in c for c in self.plasma.comandos))  # the panel doesn't even blink

    def test_parada_no_meio_e_terminada_depois(self):
        for depois in ("atualizar", "desinstalar"):
            with self.subTest(depois):
                self.recomecar()
                with mock.patch.object(atualizar, "_voltar", side_effect=OSError("sem luz")), \
                        self.assertRaises(ErroDeTeste):
                    self.atualizar(falhar=lambda _, c: c == sistema.RECARREGAR_KWIN)
                self.assertFalse((self.dados / self.SOLTO).exists())
                getattr(self, depois)()
                if depois == "atualizar":
                    self.conferir_registro()
                    self.desinstalar()
                self.assertEqual(foto(self.casa), self.antes)


class TesteFalha(ComEntrega1):
    """If anything fails, entrega 1 comes back as it was. Never Dracula, which came before it."""

    def conferir_volta(self, barra_parou=True):
        self.assertEqual(foto_completa(self.casa), self.entrega1)
        self.assertEqual(self.plasma.efeitos, ORIGINAIS)
        self.assertTrue(self.plasma.barra_viva)
        self.assertEqual(any("stop" in c for c in self.plasma.comandos), barra_parou)
        self.assertIn("Tudo voltou a ser como antes da atualização", self.saida.getvalue())
        self.assertNotIn("Gratia Plena atualizado", self.saida.getvalue())
        self.assertNotIn("Backup guardado", self.saida.getvalue())
        self.limpar_mensagens()

    def conferir_segunda_tentativa(self):
        self.atualizar(areas=[["org.kde.image", self.sexta]])
        self.assertEqual(self.registro()["versao"], 2)
        self.assertEqual(self.valor(*ICONES), "GratiaPlena")
        self.assertEqual(self.plasma.efeitos, NOVOS)
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)

    def passos(self):
        """The commands of an update that works, before the restart."""
        self.atualizar()
        comandos = self.plasma.comandos[:self.plasma.posicao("reset-failed")]
        self.recomecar()
        return list(enumerate(comandos, 1))

    def test_falha_na_atualizacao_volta_a_v1(self):
        for n, comando in self.passos():
            if "/Effects" in comando:
                continue  # these don't block the update: TesteEfeitos
            with self.subTest(comando=comando[:7]):
                with self.assertRaises(ErroDeTeste):
                    self.atualizar(areas=[["org.kde.image", self.sexta]],
                                   falhar=lambda i, _, n=n: i == n)
                self.conferir_volta()
        self.conferir_segunda_tentativa()

    def test_interrupcao_em_cada_comando(self):
        for n, comando in self.passos():
            with self.subTest(comando=comando[:7]):
                def enviar(_, n=n):
                    if len(self.plasma.comandos) >= n:  # and again during the rollback
                        sinalizar(signal.SIGINT)
                with self.assertRaises(KeyboardInterrupt):
                    self.atualizar(areas=[["org.kde.image", self.sexta]], ao_chamar=enviar)
                self.conferir_volta()
        self.conferir_segunda_tentativa()

    def test_sinal_logo_depois_de_outra_falha(self):
        """There's no gap between the failure and the start of the rollback either."""
        ignorar, enviados = sistema._ignorar_sinais, []

        def atrasada():
            if not enviados:
                enviados.append(True)
                sinalizar(signal.SIGINT)
            ignorar()
            sinalizar(signal.SIGINT)

        with mock.patch.object(sistema, "_ignorar_sinais", atrasada), \
                self.assertRaises(KeyboardInterrupt):
            self.atualizar(falhar=lambda _, c: c[0] == "plasma-changeicons")
        self.assertTrue(enviados)
        self.conferir_volta()

    def test_interrupcao_enquanto_espera_o_kwin(self):
        self.pausas = mock.Mock(append=lambda _: sinalizar(signal.SIGTERM))
        with self.assertRaises(KeyboardInterrupt):
            self.atualizar(recusas_do_kwin=5)
        self.pausas = []
        self.conferir_volta()

    def test_disco_cheio_em_cada_copia_do_tema(self):
        for acao, tipo in (("disco cheio", OSError), ("ctrl+c", KeyboardInterrupt)):
            for quando in (1, 2, 40, -1):
                with self.subTest(acao, quando=quando), self.assertRaises(tipo):
                    with self.copia_que_para(quando, acao):
                        self.atualizar()
                self.conferir_volta(barra_parou=False)
                self.assertEqual(self.plasma.comandos, [])
        self.conferir_segunda_tentativa()

    @contextlib.contextmanager
    def copia_que_para(self, quando, acao):
        """At copy number quando (-1: the last one), copies half of it and stops."""
        copiar, feitas = shutil.copyfile, []
        novos = sum(p.is_file() for p in self.build.rglob("*")
                    if p.relative_to(self.build).as_posix().startswith(SO_DA_2))
        quando = quando if quando > 0 else novos + 1  # and the color scheme

        def trocada(origem, destino, **opcoes):
            if Path(origem).is_relative_to(self.build):
                feitas.append(destino)
                if len(feitas) == quando:
                    Path(destino).write_text("pela metade")
                    if acao == "ctrl+c":
                        sinalizar(signal.SIGINT)
                    raise OSError(28, "No space left on device")
            return copiar(origem, destino, **opcoes)

        with mock.patch.object(shutil, "copyfile", trocada):
            yield
        self.assertGreaterEqual(len(feitas), quando)

    def test_disco_cheio_ao_guardar(self):
        """Nothing had changed yet, and no half-done copy is left behind."""
        def falhar(nome):
            original = getattr(sistema, nome)

            def trocada(origem, destino, *resto):
                if "antes-de-atualizar" in str(destino):
                    raise OSError(28, "No space left on device")
                return original(origem, destino, *resto)
            return mock.patch.object(sistema, nome, trocada)

        with falhar("_copiar"), self.assertRaisesRegex(OSError, "No space"):
            self.atualizar()
        self.assertNotIn("Voltando", self.erros.getvalue())  # there's nothing to roll back from
        self.assertEqual(foto_completa(self.casa), self.entrega1)
        self.assertEqual(self.plasma.comandos, [])
        self.assertEqual(self.copias(), [])

    def test_falha_nas_outras_etapas(self):
        for nome in ("_copiar_desinstalador", "_concluir_registro"):
            for erro in (OSError(28, "No space left on device"), KeyboardInterrupt()):
                with self.subTest(nome, erro=type(erro).__name__):
                    with mock.patch.object(sistema, nome, side_effect=erro), \
                            self.assertRaises(type(erro)):
                        self.atualizar(areas=[["org.kde.image", self.sexta]])
                    self.conferir_volta(barra_parou=nome == "_concluir_registro")

    def test_falha_ao_gravar_o_registro(self):
        """At every write: the one at the start, the files' one and the one at the end."""
        gravar = sistema._gravar
        for quando in (1, 2, 3):
            feitas = []

            def trocada(caminho, dados):
                if caminho.name == "instalados.json":
                    feitas.append(caminho)
                    if len(feitas) == quando:
                        raise OSError(28, "No space left on device")
                gravar(caminho, dados)

            with self.subTest(quando), mock.patch.object(sistema, "_gravar", trocada), \
                    self.assertRaises(OSError):
                self.atualizar(areas=[["org.kde.image", self.sexta]])
            self.assertEqual(foto_completa(self.casa), self.entrega1)
            self.assertEqual(self.plasma.efeitos, ORIGINAIS)

    def test_plasma_que_nao_confirma_o_papel(self):
        with mock.patch.object(PlasmaFalso, "trocar_papel", return_value="Error: x\n"), \
                self.assertRaisesRegex(sistema.ComandoFalhou, "Error: x"):
            self.atualizar()
        self.conferir_volta()

    def test_mudancas_do_usuario_continuam_depois_da_volta(self):
        self.gravar("kwinrc", ["Desktops"], "Number", "4")
        self.entrega1 = foto_completa(self.casa)
        with self.assertRaises(ErroDeTeste):
            self.atualizar(falhar=lambda _, c: c[0] == "plasma-changeicons")
        self.conferir_volta()

    def test_configuracao_atras_de_um_link(self):
        """The symlink showed up after the first backup, so the new copy is the one that keeps it."""
        alvo = self.casa / "dotfiles/kwinrc"
        alvo.parent.mkdir()
        (self.config / "kwinrc").rename(alvo)
        (self.config / "kwinrc").symlink_to(alvo)
        self.entrega1 = foto_completa(self.casa)
        with self.assertRaises(ErroDeTeste):
            self.atualizar(falhar=lambda _, c: "evaluateScript" in str(c))
        self.conferir_volta()

    def test_arquivo_do_tema_apagado_antes(self):
        """Goes back to missing, instead of showing up."""
        (self.dados / "aurorae/themes/GratiaPlena/close.svg").unlink()
        self.entrega1 = foto_completa(self.casa)
        with self.assertRaises(ErroDeTeste):
            self.atualizar(falhar=lambda _, c: c[0] == "plasma-changeicons")
        self.conferir_volta()

    def test_sem_links_no_sistema_de_arquivos(self):
        with mock.patch.object(os, "link", side_effect=OSError("não aceita")), \
                self.assertRaises(ErroDeTeste):
            self.atualizar(falhar=lambda _, c: c[0] == "plasma-changeicons")
        self.conferir_volta()

    def test_barra_que_nao_volta_depois_da_volta(self):
        with self.assertRaises(ErroDeTeste) as erro:
            self.atualizar(falhar=lambda _, c: c[0] == "plasma-changeicons" or "start" in c)
        self.assertEqual(foto_completa(self.casa), self.entrega1)
        self.assertIn("a barra não voltou", "\n".join(erro.exception.__notes__))


class TesteParadaNoMeio(ComEntrega1):
    """The power went out, or the rollback failed too: the next run sorts it out."""

    def parar(self):
        with mock.patch.object(atualizar, "_voltar", side_effect=OSError("sem luz")), \
                self.assertRaises(ErroDeTeste) as erro:
            self.atualizar(falhar=lambda _, c: "evaluateScript" in str(c))
        self.assertEqual(self.registro()["atualizando"], self.copias()[0].name)
        self.limpar_mensagens()
        return erro.exception

    def test_proxima_execucao_volta_e_recomeca(self):
        self.parar()
        self.gravar("kwinrc", ["Desktops"], "Number", "4")  # changed something in the meantime
        vistos = []
        planejar = atualizar.planejar

        def espiar(casa, registro):
            vistos.append((foto(casa), dict(registro)))
            return planejar(casa, registro)

        with mock.patch.object(atualizar, "planejar", espiar):
            self.atualizar()
        # before trying again, everything was already back to entrega 1
        (visto, registro), = vistos
        self.assertEqual(visto, {rel: item for rel, item in self.entrega1.items()
                                 if not rel.startswith(".local/share/gratiaplena")})
        self.assertEqual((registro["versao"], registro["valores"]), (1, {}))
        self.assertIn("parou no meio", self.saida.getvalue())
        guardada, = self.guarda.glob("antes-de-desfazer-*")
        self.assertIn("Number=4", (guardada / "arquivos/.config/kwinrc").read_text())
        self.assertIn(str(guardada), self.saida.getvalue())
        self.assertEqual(self.registro()["versao"], 2)
        self.assertEqual(self.plasma.efeitos, NOVOS)
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)

    def test_desinstalar_direto_volta_ao_dracula(self):
        self.parar()
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)
        self.assertEqual(self.plasma.efeitos, ORIGINAIS)

    def test_volta_que_falha_pode_ser_repetida(self):
        self.parar()
        for alvo in ("_parar_barra", "restaurar", "_guardar_estado", "_remover_tema"):
            with self.subTest(alvo):
                with mock.patch.object(sistema, alvo, side_effect=OSError("x")), \
                        self.assertRaises(OSError) as erro:
                    self.atualizar()
                nota = "\n".join(erro.exception.__notes__)
                self.assertIn(str(self.copias()[0]), nota)
                self.assertIn("./install.sh", nota)
                self.assertTrue(self.plasma.barra_viva)
                self.assertIsNotNone(self.registro()["atualizando"])
        self.atualizar()
        self.assertEqual(self.registro()["versao"], 2)

    @contextlib.contextmanager
    def falha_depois_do_registro_final(self, erro):
        concluir = sistema._concluir_registro

        def trocada(*argumentos):
            concluir(*argumentos)
            self.assertIsNone(self.registro()["atualizando"])
            raise erro

        with mock.patch.object(sistema, "_concluir_registro", trocada), \
                self.assertRaises(type(erro)):
            yield

    def test_volta_que_para_depois_do_registro_final(self):
        """What already went back can't be mistaken for the user's choice."""
        for erro in (OSError(5, "Input/output error"), KeyboardInterrupt()):
            with self.subTest(type(erro).__name__):
                self.recomecar()
                with self.falha_depois_do_registro_final(erro), \
                        mock.patch.object(sistema, "conferir", side_effect=OSError("sem luz")):
                    self.atualizar()
                self.assertEqual(self.registro()["atualizando"], self.copias()[0].name)
                self.assertEqual(self.registro()["versao"], 1)
                self.atualizar(areas=[["org.kde.image", self.sexta]])
                self.assertEqual(self.registro()["versao"], 2)
                self.assertEqual(self.valor(*BLOQUEIO), "gratiaplena")
                self.assertEqual(self.plasma.efeitos, NOVOS)
                self.desinstalar()
                self.assertEqual(foto(self.casa), self.antes)

    def test_volta_mesmo_sem_poder_marcar_o_registro(self):
        gravar, falhas = sistema._gravar, []

        def trocada(caminho, dados):
            if (caminho.name == "instalados.json" and dados["atualizando"]
                    and self.registro().get("versao") == 2):
                falhas.append(caminho)
                raise OSError(28, "No space left on device")
            gravar(caminho, dados)

        with self.falha_depois_do_registro_final(OSError(5, "Input/output error")), \
                mock.patch.object(sistema, "_gravar", trocada):
            self.atualizar()
        self.assertEqual(len(falhas), 1)
        self.assertEqual(foto_completa(self.casa), self.entrega1)
        self.assertEqual(self.plasma.efeitos, ORIGINAIS)

    def test_desinstalador_antigo_so_volta_no_fim(self):
        """With a half-done rollback, entrega 1's wouldn't know how to remove our effect."""
        repor = atualizar.repor_efeitos
        with mock.patch.object(atualizar, "repor_efeitos", side_effect=OSError("sem luz")), \
                self.assertRaises(ErroDeTeste):
            self.atualizar(falhar=lambda _, c: "evaluateScript" in str(c))
        self.assertIn(movimento.ID, self.plasma.efeitos)
        self.assertTrue((self.guarda / "gratia/atualizar.py").is_file())
        self.assertIs(atualizar.repor_efeitos, repor)
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)
        self.assertEqual(self.plasma.efeitos, ORIGINAIS)

    def test_volta_automatica_que_falha_explica(self):
        with mock.patch.object(sistema, "restaurar", side_effect=OSError("sem espaço")), \
                self.assertRaises(ErroDeTeste) as erro:
            self.atualizar(falhar=lambda _, c: c[0] == "plasma-changeicons")
        nota = "\n".join(erro.exception.__notes__)
        for trecho in ("sem espaço", str(self.copias()[0]), "./install.sh"):
            self.assertIn(trecho, nota)
        self.atualizar()
        self.assertEqual(self.registro()["versao"], 2)

    def test_copia_apagada_a_mao(self):
        self.parar()
        shutil.rmtree(self.copias()[0])
        self.atualizar()
        self.assertEqual(self.registro()["versao"], 2)
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)


class Queda(BaseException):
    """Power's out: from here on nothing else reaches the disk."""


class TestePacoteDoPapel(ComEntrega1):
    """The worst case of all: if the plugin's main.qml exists and doesn't compile, the lock screen
    crashes with the user locked out. If it's missing, there's just no background.
    """

    PACOTE = "plasma/wallpapers/gratiaplena"

    def setUp(self):
        super().setUp()
        self.pacote = self.dados / self.PACOTE
        self.principal = self.pacote / "contents/ui/main.qml"
        self.versoes = [self.ler(self.build / self.PACOTE)]
        # every dated folder on a different second, without waiting for it
        horas = (f"20260101-{n:06}" for n in range(10**6))
        relogio = mock.patch.object(
            sistema.time, "strftime",
            side_effect=lambda f: f.replace("%Y%m%d-%H%M%S", next(horas)))
        relogio.start()
        self.addCleanup(relogio.stop)

    @staticmethod
    def ler(pasta):
        return {p.relative_to(pasta).as_posix(): p.read_bytes()
                for p in pasta.rglob("*") if p.is_file()}

    def versao_nova(self, arquivo_novo):
        """Another version of the package, with two files changed and the same main.qml."""
        ui = self.copiar_build() / self.PACOTE / "contents/ui"
        if arquivo_novo:
            (ui / "Novo.qml").write_text("Item { }")
        for nome in ("Dolorosa.qml", "horas_canonicas.js"):
            (ui / nome).write_text("da versão nova")
        self.versoes.append(self.ler(self.build / self.PACOTE))

    def versao_menor(self):
        """The previous one had one more file, and its main.qml could be using it."""
        extra = self.copiar_build() / self.PACOTE / "contents/ui/Extra.qml"
        extra.write_text("Item { }")
        self.versoes = [self.ler(self.build / self.PACOTE)]
        self.atualizar()
        extra.unlink()
        self.versoes.append(self.ler(self.build / self.PACOTE))

    def conferir_pacote(self, bloqueio_precisa_dele):
        if self.principal.exists():
            pacote = self.ler(self.pacote)
            self.assertTrue(any(versao.items() <= pacote.items() for versao in self.versoes),
                            "há um main.qml sem os outros arquivos da mesma versão")
        elif bloqueio_precisa_dele:
            self.assertNotEqual(self.valor(*BLOQUEIO), "gratiaplena")

    @contextlib.contextmanager
    def vigiar(self, passo):
        """Calls passo(paths) before every change on disk. Copying the theme also goes through the
        state where only half of it was written.
        """
        def trocar(dono, nome):
            original = getattr(dono, nome)

            def vigiada(*argumentos, **opcoes):
                caminhos = [str(a) for a in argumentos if isinstance(a, str | Path)]
                passo(caminhos)
                if nome == "copyfile":
                    dados = Path(argumentos[0]).read_bytes()
                    Path(argumentos[1]).write_bytes(dados[:len(dados) // 2])
                    passo(caminhos)
                return original(*argumentos, **opcoes)
            return mock.patch.object(dono, nome, vigiada)

        with contextlib.ExitStack() as pilha:
            for dono, nome in (
                    (os, "replace"), (os, "rename"), (os, "unlink"), (os, "link"),
                    (os, "mkdir"), (os, "rmdir"), (os, "fsync"), (shutil, "copyfile"),
                    (shutil, "copy2"), (Path, "write_text")):
                pilha.enter_context(trocar(dono, nome))
            yield

    def falhar_no_fim(self):
        """On the last command before the restart: with the wallpaper swapped, it's another one."""
        ultimo = sistema.RECARREGAR_KWIN if len(self.versoes) > 1 else [
            *atualizar.RODAR_SCRIPT, atualizar.TROCAR_PAPEL]
        with self.assertRaises(ErroDeTeste):
            self.atualizar(falhar=lambda _, c: c == ultimo
                           and sistema.PARAR_BARRA not in self.plasma.comandos)

    # name -> (setup, what I watch, the lock screen can't be left without the package)
    def cenarios(self):
        nada, recomeco = (lambda: None), lambda: self.desinstalar()
        nova = lambda arquivo_novo=True: (self.atualizar(), self.versao_nova(arquivo_novo))
        return {
            "atualizar": (nada, self.atualizar, True),
            "atualizar e voltar": (nada, self.falhar_no_fim, True),
            "desinstalar": (self.atualizar, self.desinstalar, True),
            "instalar": (recomeco, self.atualizar, True),
            "instalar e desfazer": (recomeco, self.falhar_no_fim, True),
            "trocar de versão": (nova, self.atualizar, False),
            "trocar de versão e voltar": (nova, self.falhar_no_fim, False),
            "trocar sem arquivo novo e voltar": (
                lambda: nova(False), self.falhar_no_fim, False),
            "tirar um arquivo": (self.versao_menor, self.atualizar, False),
            "tirar um arquivo e voltar": (self.versao_menor, self.falhar_no_fim, False),
        }

    def test_main_qml_nunca_existe_sem_o_resto(self):
        for nome in self.cenarios():
            with self.subTest(nome):
                self.recomecar()
                preparar, acao, precisa = self.cenarios()[nome]
                preparar()
                vistos = []

                def passo(caminhos):
                    vistos.append(self.principal.exists())
                    self.conferir_pacote(precisa)

                with self.vigiar(passo):
                    acao()
                self.conferir_pacote(precisa)
                self.assertEqual(set(vistos), {True, False})  # saw the swap happen

    def test_queda_de_energia(self):
        """At scattered points, and at the ones that touch main.qml."""
        for nome in self.cenarios():
            self.recomecar()
            preparar, acao, precisa = self.cenarios()[nome]
            preparar()
            passos = []
            with self.vigiar(passos.append):
                acao()
            pontos = [n for n, caminhos in enumerate(passos)
                      if n % 197 == 0 or any("main.qml" in c for c in caminhos)]
            for vez, ponto in enumerate(pontos):
                with self.subTest(nome, ponto=ponto):
                    self.recomecar()
                    preparar, acao, precisa = self.cenarios()[nome]
                    preparar()
                    feitos = []

                    def passo(caminhos):
                        feitos.append(caminhos)
                        if len(feitos) > ponto:
                            raise Queda

                    sem_luz = mock.patch.object(PlasmaFalso, "__call__", autospec=True,
                                                side_effect=self.sem_luz(feitos, ponto))
                    with sem_luz, self.vigiar(passo), contextlib.suppress(Queda):
                        acao()
                    self.assertGreater(len(feitos), ponto)
                    self.conferir_pacote(precisa)
                    self.recuperar(instalar=vez % 2)

    @staticmethod
    def sem_luz(feitos, ponto):
        original = PlasmaFalso.__call__

        def chamar(plasma, comando):
            if len(feitos) > ponto:
                raise Queda
            return original(plasma, comando)
        return chamar

    def recuperar(self, instalar):
        """What you can do after turning it back on: either one fixes it."""
        self.plasma.areas = [["org.kde.image", self.sexta]]
        if instalar:
            self.atualizar()
            self.assertEqual(self.valor(*BLOQUEIO), "gratiaplena")
            pacote = self.ler(self.pacote)
            self.assertLessEqual(self.versoes[-1].items(), pacote.items())
        with contextlib.suppress(sistema.SemBackup):  # it was already done
            self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)

    def test_main_qml_que_nao_sai_segura_o_pacote(self):
        self.atualizar()
        tirar = mock.patch.object(sistema, "_tirar_principal", side_effect=OSError("preso"))
        with tirar:
            self.desinstalar()
        self.conferir_pacote(True)
        self.assertTrue(self.principal.exists())
        self.assertFalse((self.config / "kscreenlockerrc").exists())
        self.assertIn(str(self.principal), self.erros.getvalue())
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)

    def test_disco_cheio_no_main_qml(self):
        """A copy that stops halfway never shows up under its real name."""
        copiar = shutil.copyfile

        def cheia(origem, destino, **opcoes):
            if Path(origem).name == "main.qml":
                Path(destino).write_text("pela met")
                raise OSError(28, "No space left on device")
            return copiar(origem, destino, **opcoes)

        with mock.patch.object(shutil, "copyfile", cheia), self.assertRaises(OSError):
            self.atualizar()
        self.assertEqual(foto_completa(self.casa), self.entrega1)


class TesteOrdemNoDisco(ComEntrega1):
    """btrfs can keep one change and lose another that came before. What the rollback uses has to
    be on disk (fsync) before the change it protects against.
    """

    def gravar_passos(self, acao, **opcoes):
        """[(what was done, path)] in order, along with Plasma's commands."""
        self.passos = []

        def espiar(nome, caminho):
            original = getattr(os, nome)

            def espiada(*argumentos, **resto):
                alvo = str(caminho(*argumentos))
                resultado = original(*argumentos, **resto)
                self.passos.append((nome, alvo))
                return resultado
            return mock.patch.object(os, nome, espiada)

        with espiar("fsync", lambda fd: os.readlink(f"/proc/self/fd/{fd}")), \
                espiar("replace", lambda _, destino: destino), \
                espiar("rename", lambda _, destino: destino), \
                espiar("unlink", lambda caminho, **_: caminho), \
                espiar("link", lambda _, destino, **__: destino):
            acao(ao_chamar=lambda comando: self.passos.append(("comando", comando[0])),
                 **opcoes)

    def onde(self, feito, caminho, depois=-1):
        """The position of the first of these steps after another one."""
        for n, passo in enumerate(self.passos):
            if n > depois and passo == (feito, str(caminho)):
                return n
        self.fail(f"não houve {feito} de {caminho} depois do passo {depois}")

    def primeira_mudanca(self):
        """The first change outside the copies and the record."""
        def protegido(caminho):
            return Path(caminho).is_relative_to(self.guarda) and not Path(
                caminho).name.startswith(("gratia", "desinstalar", ".gratia", ".desinst"))
        return next(n for n, (feito, caminho) in enumerate(self.passos)
                    if feito in ("replace", "rename", "unlink")
                    and not protegido(caminho)
                    or feito == "comando" and caminho not in ("fc-list", "systemctl",
                                                              "busctl"))

    def conferir_registro_firmado(self, limite, depois=-1):
        """Content, swap and folder, in that order, before step limite."""
        registro = self.guarda / "instalados.json"
        n = self.onde("fsync", registro.with_suffix(".tmp"), depois)
        n = self.onde("replace", registro, n)
        n = self.onde("fsync", self.guarda, n)
        self.assertLess(n, limite)
        return n

    def conferir_copia_firmada(self, copia, limite):
        """Every file and folder of the copy, then its name, before the limit."""
        parcial = copia.with_name(f"{copia.name}.incompleta")
        nome = self.onde("rename", copia)
        for item in [copia, *copia.rglob("*")]:
            if not item.is_symlink():
                self.assertLess(self.onde("fsync", parcial / item.relative_to(copia)),
                                nome, item)
        n = self.onde("fsync", self.guarda, nome)
        self.assertLess(n, limite)
        return n

    def primeiro_do_tema(self):
        return next(n for n, (feito, caminho) in enumerate(self.passos)
                    if feito == "replace" and Path(caminho).is_relative_to(self.dados)
                    and not Path(caminho).is_relative_to(self.guarda))

    def test_atualizar(self):
        self.gravar_passos(self.atualizar)
        copia, = self.copias()
        mudanca, tema = self.primeira_mudanca(), self.primeiro_do_tema()
        self.assertTrue((copia / "anterior/tema/color-schemes/GratiaPlena.colors").exists())
        firmada = self.conferir_copia_firmada(copia, mudanca)
        # "atualizando" before any change; the file list before the theme
        marcado = self.conferir_registro_firmado(mudanca, depois=firmada)
        self.conferir_registro_firmado(tema, depois=marcado)

    def test_registro_final_so_depois_da_configuracao(self):
        """Otherwise it would say we wrote values that never made it to disk."""
        self.gravar_passos(self.atualizar)
        ultimo = max(n for n, (feito, nome) in enumerate(self.passos)
                     if feito == "comando" and nome != "systemctl")
        for rel in ("kwinrc", "kdeglobals", "kscreenlockerrc", ""):
            n = self.onde("fsync", self.config / rel, ultimo)
            self.assertLess(n, self.onde("replace", self.guarda / "instalados.json", ultimo))
        # and "papel" only after what plasmashell saved on exit
        reinicio = max(n for n, passo in enumerate(self.passos)
                       if passo == ("comando", "systemctl"))
        self.assertLess(self.onde("fsync", self.casa / BARRA, reinicio),
                        self.onde("replace", self.guarda / "instalados.json", reinicio))

    def test_instalacao_nova(self):
        self.desinstalar()
        self.gravar_passos(self.atualizar)
        # the manifest vouches for the copies: it comes after them and before the first change
        manifesto = self.onde("replace", self.backup / "manifesto.json")
        for item in self.backup.rglob("*"):
            if item.name != "manifesto.json":
                self.assertLess(self.onde("fsync", item), manifesto, item)
        n = self.onde("fsync", self.guarda, self.onde("fsync", self.backup, manifesto))
        self.assertLess(n, self.primeira_mudanca())
        self.conferir_registro_firmado(self.primeiro_do_tema())

    def test_desinstalar(self):
        self.atualizar()
        self.gravar_passos(self.desinstalar)
        copia, = self.guarda.glob("antes-de-desfazer-*")
        mudanca = self.primeira_mudanca()
        firmada = self.conferir_copia_firmada(copia, mudanca)
        self.conferir_registro_firmado(mudanca, depois=firmada)

    def test_registro_sai_antes_do_backup(self):
        """The bug this order avoids: a record without a backup, and then nothing works anymore."""
        self.atualizar()
        self.gravar_passos(self.desinstalar)
        saida = self.onde("unlink", self.guarda / "instalados.json")
        arquivado, = self.guarda.glob("backup-*")
        self.assertLess(self.onde("fsync", self.guarda, saida),
                        self.onde("rename", arquivado))

    def test_volta(self):
        """The old record only after everything else; the copy only leaves after it."""
        with self.assertRaises(ErroDeTeste):
            self.gravar_passos(self.atualizar,
                               falhar=lambda _, c: atualizar.TROCAR_PAPEL in c)
        registro = max(n for n, passo in enumerate(self.passos)
                       if passo == ("replace", str(self.guarda / "instalados.json")))
        firmado = self.onde("fsync", self.guarda, registro)
        apagada = next(n for n, (feito, caminho) in enumerate(self.passos)
                       if feito == "unlink" and n > registro)
        self.assertLess(firmado, apagada)
        parada = max(n for n, passo in enumerate(self.passos[:registro])
                     if passo == ("comando", "busctl"))
        esquema = "color-schemes/GratiaPlena.colors"
        for feito, caminho in (
                ("unlink", self.dados / "icons/GratiaPlena/index.theme"),
                ("replace", self.dados / esquema), ("replace", self.config / "kwinrc"),
                ("unlink", self.config / "kscreenlockerrc")):
            n = self.onde(feito, caminho, parada)
            # a folder that left along with it counts for the one that stayed around it
            pasta = next(p for p in Path(caminho).parents if p.exists())
            self.assertLess(self.onde("fsync", pasta, n), registro, caminho)

    def test_item_que_a_volta_apaga(self):
        """Removals go to disk too: ~/.gtkrc-2.0 is the only item at the root of the home folder."""
        item = self.casa / ".gtkrc-2.0"
        item.write_text("criado depois")
        self.gravar_passos(lambda **_: sistema._tirar(item))
        self.assertEqual(self.passos, [("unlink", str(item)), ("fsync", str(self.casa))])

    def test_sem_o_registro_novo_a_atualizacao_travaria(self):
        """The bug this order avoids: new files with the old record."""
        antigo = (self.guarda / "instalados.json").read_bytes()
        self.atualizar()
        (self.guarda / "instalados.json").write_bytes(antigo)
        with self.assertRaises(sistema.ArquivoExistente):
            self.atualizar()


class TesteRecusas(ComEntrega1):
    def conferir_recusa(self, erro):
        antes = foto_completa(self.casa)
        with self.assertRaises(erro) as recusa:
            self.atualizar()
        self.assertEqual(foto_completa(self.casa), antes)
        self.assertEqual(self.plasma.comandos, [])
        return str(recusa.exception)

    def test_configuracao_que_muda_durante_a_copia(self):
        copiar = sistema._copiar_itens

        def mudando(casa, itens, destino):
            self.pausas.append(None)  # just so the value is always different
            self.gravar("kwinrc", ["Desktops"], "Number", str(len(self.pausas)))
            copiar(casa, itens, destino)

        for acao in ("atualizar", "instalar"):
            with self.subTest(acao):
                if acao == "instalar":
                    self.desinstalar()
                    self.limpar_mensagens()
                with mock.patch.object(sistema, "_copiar_itens", mudando), \
                        self.assertRaisesRegex(
                            sistema.BackupDanificado,
                            "mudou enquanto era copiada. Nada foi alterado: basta rodar"):
                    self.atualizar()
                self.assertFalse(self.plasma.usou("kwriteconfig6"))
                self.assertNotIn("Voltando", self.erros.getvalue())
        self.atualizar()

    def test_backup_danificado(self):
        (self.backup / "arquivos/.config/kwinrc").write_text("estragado")
        self.conferir_recusa(sistema.BackupDanificado)

    def test_backup_sem_manifesto_com_o_tema_instalado(self):
        """A backup made now would save the theme itself as if it were the old config."""
        (self.backup / "manifesto.json").unlink()
        self.assertIn("Nada foi alterado", self.conferir_recusa(sistema.SemBackup))

    def test_icones_de_outra_pessoa_no_caminho(self):
        alheio = self.dados / "icons/GratiaPlena/index.theme"
        alheio.parent.mkdir(parents=True)
        alheio.write_text("meu")
        self.assertIn(str(alheio), self.conferir_recusa(sistema.ArquivoExistente))


class TesteBackupSemManifesto(ComCasa):
    def test_backup_sem_manifesto_e_movido_e_nao_apagado(self):
        guardado = self.backup / "arquivos/.config/kdeglobals"
        guardado.parent.mkdir(parents=True)
        guardado.write_text("pode ser o único que resta")
        self.instalar()
        movido, = self.guarda.glob("backup-incompleto-*")
        self.assertEqual((movido / "arquivos/.config/kdeglobals").read_text(),
                         "pode ser o único que resta")
        self.assertIn(str(movido), self.saida.getvalue())
        self.assertTrue((self.backup / "manifesto.json").exists())
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)


class TesteLerConfig(unittest.TestCase):
    def test_formato_do_kde(self):
        self.assertEqual(atualizar._ler_config(
            "solta=1\n# nota=x\n[A][B c]\nchave = valor=com igual \nvazia=\n"
            "Theme[$e]=x\n[D][$i]\n\nk=v\nsem valor\n"), {
                ((), "solta"): "1",
                (("A", "B c"), "chave"): "valor=com igual",
                (("A", "B c"), "vazia"): "",
                (("A", "B c"), "Theme"): "x",
                (("D",), "k"): "v"})


if __name__ == "__main__":
    unittest.main()
