"""The icons: who answers to each name and what's left to Breeze."""

import configparser
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from gratia import icones, icones_de_linha, paleta

# drawing -> names apps ask for
APELIDOS = {
    "firefox": ["firefox", "org.mozilla.firefox"],
    "vscode": ["vscode", "com.visualstudio.code", "code"],
    "spotify": ["com.spotify.Client", "spotify", "spotify-client",
                "rocks.spotifast.Spotifast"],
    "discord": ["discord", "com.discordapp.Discord"],
    "dolphin": ["org.kde.dolphin", "system-file-manager"],
    "terminal": ["utilities-terminal", "org.kde.konsole", "org.gnome.Ptyxis"],
    "steam": ["steam"],
    "obs": ["com.obsproject.Studio"],
    "dbeaver": ["io.dbeaver.DBeaverCommunity", "dbeaver"],
    "ajustes": ["preferences-system", "systemsettings"],
    "loja": ["plasmadiscover"],
    "editor": ["kwrite", "kate"],
    "claude": ["claude-desktop"],
    "mgba": ["io.mgba.mGBA"],
    "globo": ["internet-web-browser", "web-browser"],
    "medidor": ["org.kde.plasma-systemmonitor", "utilities-system-monitor"],
}
PASTAS = ["folder", "inode-directory", "user-home"]
LIXEIRAS = ["user-trash", "user-trash-full"]
# names for the same symbol
COM_SIMBOLO = [["folder-documents"], ["folder-download", "folder-downloads"],
               ["folder-music"], ["folder-pictures"], ["folder-videos"],
               ["folder-templates"], ["folder-public", "folder-publicshare"]]
DESENHADAS = ["apps/scalable", "places/scalable"]
SVG = "{http://www.w3.org/2000/svg}"

LANCADOR_DO_SNAP = """[Desktop Entry]
X-SnapInstanceName=spotify
Type=Application
Name=Spotify
Icon=/var/lib/snapd/snap/spotify/current/icone.png
Exec=/var/lib/snapd/snap/bin/spotify %U
MimeType=x-scheme-handler/spotify;
StartupWMClass=spotify

"""


# A tiny Breeze: folder -> (index.theme section, icons). The folders for scaled screens are
# symlinks to the regular ones, just like in the real thing.
BREEZE = {
    "actions/16": ("Size=16\nContext=Actions\nType=Fixed",
                   ["folder-new", "folder-new-tab", "document-open", "folderol"]),
    "actions/32": ("Size=32\nContext=Actions\nType=Scalable\nMinSize=32\nMaxSize=256",
                   ["folder-new", "folder-new-tab", "code-class"]),
    "mimetypes/22": ("Size=22\nContext=MimeTypes\nType=Scalable\nMinSize=22\nMaxSize=24",
                     ["inode-directory", "text-plain"]),
    "mimetypes/22@2x": ("Size=22\nScale=2\nContext=MimeTypes\nType=Scalable\n"
                        "MinSize=22\nMaxSize=24", "mimetypes/22"),
    "places/22": ("Size=22\nContext=Places\nType=Fixed",
                  ["folder", "folder-git", "folder-music", "folder-music-symbolic",
                   "user-desktop"]),
    "places/22@2x": ("Size=22\nScale=2\nContext=Places\nType=Fixed", "places/22"),
    "places/64": ("Size=64\nContext=Places\nType=Fixed", ["folder", "folder-git"]),
    "preferences/22": ("Size=22\nContext=Applications\nType=Fixed",
                       ["preferences-system", "preferences-system-users"]),
    "status/16": ("Size=16\nContext=Status\nType=Fixed", ["battery-080"]),
}
# The ones our theme has to repeat.
REPETIDOS = {
    "actions/16": ["folder-new-tab"],
    "actions/32": ["code-class", "folder-new-tab"],
    "places/22": ["folder-git"],
    "places/22@2x": ["folder-git"],
    "places/64": ["folder-git"],
    "preferences/22": ["preferences-system-users"],
}


def criar_breeze(raiz):
    comuns = ",".join(pasta for pasta in BREEZE if "@" not in pasta)
    ampliadas = ",".join(pasta for pasta in BREEZE if "@" in pasta)
    secoes = [f"[Icon Theme]\nName=Breeze\nDirectories={comuns}\n"
              f"ScaledDirectories={ampliadas}\n"]
    for pasta, (secao, nomes) in BREEZE.items():
        secoes.append(f"[{pasta}]\n{secao}\n")
        if isinstance(nomes, str):
            (raiz / pasta).symlink_to(raiz / nomes)
            continue
        (raiz / pasta).mkdir(parents=True)
        for nome in nomes:
            (raiz / pasta / f"{nome}.svg").write_text(f"{pasta} {nome}")
    (raiz / "index.theme").write_text("\n".join(secoes))
    return raiz


def ler(texto):
    ini = configparser.ConfigParser(interpolation=None)
    ini.optionxform = str
    ini.read_string(texto)
    return ini


class TesteIcones(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tons = paleta.carregar()
        pasta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(pasta.cleanup)
        cls.destino = Path(pasta.name)
        cls.breeze = criar_breeze(cls.destino / "breeze")
        cls.tema = icones.gerar(cls.tons, cls.destino, spotify=cls.destino / "nao-existe",
                                breeze=cls.breeze)
        cls.indice = ler((cls.tema / "index.theme").read_text(encoding="utf-8"))

    def app(self, nome):
        return self.tema / "apps/scalable" / f"{nome}.svg"

    def lugar(self, nome):
        return self.tema / "places/scalable" / f"{nome}.svg"

    def svgs(self):
        """The ones drawn here, without Breeze's repeats."""
        return sorted(a for pasta in DESENHADAS for a in (self.tema / pasta).glob("*.svg"))

    def test_pasta_do_tema(self):
        self.assertEqual(self.tema, self.destino / "icons" / "GratiaPlena")

    def test_todo_apelido_existe(self):
        for desenho, nomes in APELIDOS.items():
            for nome in nomes:
                with self.subTest(desenho=desenho, nome=nome):
                    raiz = ET.parse(self.app(nome)).getroot()
                    self.assertEqual(raiz.tag, f"{SVG}svg")
                    self.assertEqual(raiz.get("viewBox"), "0 0 96 96")
                    self.assertEqual(self.app(nome).read_bytes(),
                                     self.app(nomes[0]).read_bytes())

    def test_um_desenho_por_aplicativo(self):
        desenhos = {self.app(nomes[0]).read_bytes() for nomes in APELIDOS.values()}
        self.assertEqual(len(desenhos), len(APELIDOS))

    def test_nada_alem_do_previsto(self):
        """One extra name would change some other app's icon."""
        lugares = {*PASTAS, *LIXEIRAS, "user-desktop", *(n for nomes in COM_SIMBOLO for n in nomes)}
        apps = {nome for nomes in APELIDOS.values() for nome in nomes}
        self.assertEqual({a.stem for a in self.svgs() if a.parts[-3] == "apps"}, apps)
        self.assertEqual({a.stem for a in self.svgs() if a.parts[-3] == "places"}, lugares)

    def test_arquivos_de_verdade(self):
        """The installer copies files. Symlinks would depend on the copy order."""
        for arquivo in self.tema.rglob("*"):
            self.assertFalse(arquivo.is_symlink(), arquivo.name)

    def test_pastas_e_lixeira(self):
        pasta = self.lugar("folder").read_bytes()
        # Dolphin is the same folder, just without the star
        lisa, comum = (list(ET.parse(a).getroot()) for a in
                       (self.app("org.kde.dolphin"), self.lugar("folder")))
        self.assertEqual(*([ET.tostring(e).strip() for e in formas]
                           for formas in (lisa[1:], comum[1:-1])))
        self.assertEqual(pasta, self.lugar("user-home").read_bytes())
        # the name Dolphin asks for on a regular folder
        self.assertEqual(pasta, self.lugar("inode-directory").read_bytes())
        self.assertEqual(self.lugar("user-trash").read_bytes(),
                         self.lugar("user-trash-full").read_bytes())
        self.assertNotEqual(self.lugar("user-trash").read_bytes(), pasta)

    def test_area_de_trabalho_nao_e_uma_pasta(self):
        area = self.lugar("user-desktop")
        self.assertEqual(ET.parse(area).getroot().get("viewBox"), "0 0 96 96")
        self.assertNotIn(ET.parse(self.lugar("folder")).getroot()[1].get("d"),
                         area.read_text(encoding="utf-8"))

    def test_simbolos_sobre_a_pasta_aprovada(self):
        pasta = ET.parse(self.lugar("folder")).getroot()
        formas = [ET.tostring(e).strip() for e in pasta if e.tag != f"{SVG}defs"]
        vistos = set()
        formas = formas[:-1]  # the regular folder has the star where the symbol goes
        for nomes in COM_SIMBOLO:
            for nome in nomes:
                with self.subTest(nome=nome):
                    raiz = ET.parse(self.lugar(nome)).getroot()
                    todas = [e for e in raiz if e.tag != f"{SVG}defs"]
                    n = len(formas)
                    self.assertEqual([ET.tostring(e).strip() for e in todas[:n]], formas)
                    simbolo = todas[n:]
                    self.assertTrue(simbolo)
                    cores = {v for e in simbolo for f in e.iter()
                             for v in (f.get("fill"), f.get("stroke")) if v and v != "none"}
                    self.assertEqual(cores, {"url(#prata)"})
            vistos.add(self.lugar(nomes[0]).read_bytes())
        self.assertEqual(len(vistos), len(COM_SIMBOLO))

    def test_so_cores_da_paleta_e_sem_filtros(self):
        permitidas = {f"#{cor}" for cor in self.tons.values()}
        for arquivo in self.svgs():
            with self.subTest(arquivo=arquivo.name):
                raiz = ET.parse(arquivo).getroot()
                ids = {e.get("id") for e in raiz.iter() if e.get("id")}
                for e in raiz.iter():
                    self.assertNotIn(e.tag.removeprefix(SVG),
                                     ("filter", "mask", "image", "style", "clipPath"))
                    self.assertIsNone(e.get("style"))
                    for atributo in ("fill", "stroke", "stop-color"):
                        pintura = e.get(atributo)
                        if pintura is None or pintura == "none":
                            continue
                        if referencia := re.fullmatch(r"url\(#(.+)\)", pintura):
                            self.assertIn(referencia[1], ids)
                        else:
                            self.assertIn(pintura, permitidas)

    def test_icones_de_linha(self):
        """Every name has a drawing, follows the scheme's color and doesn't steal an app's."""
        dos_aplicativos = {nome for nomes in icones.APPS.values() for nome in nomes}
        self.assertEqual(set(icones_de_linha.NOMES) & dos_aplicativos,
                         set())
        for nome in ("audio-volume-muted-symbolic", "network-wireless-80-locked",
                     "battery-050-charging-profile-balanced", "configure"):
            texto = (self.tema / "linha" / "scalable" / f"{nome}.svg").read_text("utf-8")
            self.assertIn('id="current-color-scheme"', texto)
            self.assertNotIn("stroke", texto)  # GTK apps ruin strokes

    def test_nomes_que_continuam_do_breeze(self):
        """For these Breeze says more than we do: the warning's color, or that airplane mode is
        off. And
        none of them can turn into one of our names after losing what follows the hyphen.
        """
        for nome in ("kdeconnect", "dialog-warning", "data-warning", "network-flightmode-off"):
            for pedido in (nome, f"{nome}-symbolic"):
                partes = pedido.split("-")
                for n in range(1, len(partes) + 1):
                    self.assertNotIn("-".join(partes[:n]), icones.NOMES, pedido)
        for nome in ("kdeconnect-tray", "network-flightmode-on", "dialog-information"):
            self.assertIn(nome, icones.NOMES)

    def test_heranca(self):
        tema = self.indice["Icon Theme"]
        self.assertEqual(tema["Inherits"], "breeze-dark")
        # Without this the inherited line icons ignore the color scheme.
        self.assertEqual(tema["FollowsColorScheme"], "true")

    def test_pastas_declaradas(self):
        tema = self.indice["Icon Theme"]
        pastas, ampliadas = (tema[chave].split(",")
                             for chave in ("Directories", "ScaledDirectories"))
        self.assertEqual(ampliadas, ["linha-lugares/scalable@2x", "linha-lugares/scalable@3x",
                                     "places/22@2x"])
        existentes = {a.parent.relative_to(self.tema).as_posix()
                      for a in self.tema.rglob("*.svg")}
        self.assertEqual({*pastas, *ampliadas}, existentes)
        self.assertEqual(pastas[:4], ["linha/scalable", "linha-lugares/scalable", *DESENHADAS])
        # small folders are line icons at any scale; big ones are colorful
        for pasta in pastas[1:2] + ampliadas[:2]:
            self.assertEqual(self.indice[pasta]["MaxSize"], "31")
        for pasta in DESENHADAS:
            with self.subTest(pasta=pasta):
                secao = self.indice[pasta]
                self.assertEqual(secao["Type"], "Scalable")
                self.assertLessEqual(int(secao["MinSize"]), int(secao["Size"]))
                self.assertLessEqual(int(secao["Size"]), int(secao["MaxSize"]))
                self.assertGreaterEqual(int(secao["MaxSize"]), 256)
        self.assertEqual(self.indice["apps/scalable"]["Context"], "Applications")
        self.assertEqual(self.indice["places/scalable"]["Context"], "Places")

    def test_repete_do_breeze_o_que_o_kde_trocaria(self):
        """Without folder-git here, KDE grabs our folder before looking in Breeze."""
        repetidos = {}
        for arquivo in sorted(self.tema.rglob("*.svg"), key=lambda a: (a.parent, a.stem)):
            pasta = arquivo.parent.relative_to(self.tema).as_posix()
            if pasta not in DESENHADAS and not pasta.startswith("linha"):
                repetidos.setdefault(pasta, []).append(arquivo.stem)
                self.assertEqual(arquivo.read_bytes(),
                                 (self.breeze / pasta / arquivo.name).read_bytes())
        self.assertEqual(repetidos, REPETIDOS)
        original = ler((self.breeze / "index.theme").read_text())
        for pasta in REPETIDOS:
            self.assertEqual(dict(self.indice[pasta]), dict(original[pasta]))

    def test_aviso_diz_o_que_veio_do_breeze(self):
        aviso = (self.tema / "AVISO.txt").read_text(encoding="utf-8")
        for trecho in ("breeze-icon-theme", "KDE", "LGPL", "versão 3",
                       "/usr/share/licenses/breeze-icon-theme/"):
            self.assertIn(trecho, aviso)
        listadas = [linha.strip() for linha in aviso.splitlines() if linha.startswith("  ")]
        self.assertEqual(listadas, sorted(REPETIDOS))

    def test_pastas_so_a_partir_de_32(self):
        """Below this the sidebar keeps the line icons."""
        self.assertEqual(self.indice["places/scalable"]["MinSize"], "32")

    def test_apps_desde_16(self):
        self.assertEqual(self.indice["apps/scalable"]["MinSize"], "16")


class TesteLancador(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.raiz = Path(pasta.name)
        self.snap = self.raiz / "do-snap.desktop"
        self.breeze = criar_breeze(self.raiz / "breeze")
        self.lancador = self.raiz / "build/applications/spotify_spotify.desktop"

    def gerar(self):
        icones.gerar(paleta.carregar(), self.raiz / "build", spotify=self.snap,
                     breeze=self.breeze)

    def test_lancador_do_spotify(self):
        self.snap.write_text(LANCADOR_DO_SNAP, encoding="utf-8")
        self.gerar()
        texto = self.lancador.read_text(encoding="utf-8")
        original, nosso = (ler(t)["Desktop Entry"] for t in (LANCADOR_DO_SNAP, texto))
        for chave in ("Exec", "StartupWMClass"):
            self.assertEqual(nosso[chave], original[chave])
        self.assertEqual(nosso["Icon"], "com.spotify.Client")
        self.assertEqual(texto.replace("Icon=com.spotify.Client", ""),
                         LANCADOR_DO_SNAP.replace(f"Icon={original['Icon']}", ""))

    def test_sem_snap_nao_cria_lancador(self):
        self.gerar()
        self.assertFalse(self.lancador.exists())
        self.assertTrue((self.raiz / "build/icons/GratiaPlena/index.theme").is_file())

    def test_le_o_lancador_do_snap_por_padrao(self):
        self.assertEqual(
            icones.SPOTIFY_DO_SNAP,
            Path("/var/lib/snapd/desktop/applications/spotify_spotify.desktop"))


if __name__ == "__main__":
    unittest.main()
