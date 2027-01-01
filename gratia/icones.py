"""The icon theme: apps, folders and trash in layers of blue and silver.

Each drawing is 96x96, no frame, and only uses gradients, because Qt doesn't draw filters or
masks. Whatever isn't here comes from Breeze.

An annoying KDE thing: it shortens the name before looking in the inherited theme. If I
don't have folder-new, it grabs my folder instead of Breeze's folder-new. The same would
happen with the colorful folders in the sidebar. So I copy those Breeze icons in here.
"""

import configparser
import re
import shutil
from pathlib import Path

from gratia import desenhos_dos_icones, icones_de_linha

NOME = "GratiaPlena"
TEMA = f"icons/{NOME}"

# Snap points to its icon with an absolute path, and no theme can reach that. The way out is
# a launcher with the same name in the home folder, which takes precedence.
SPOTIFY_DO_SNAP = Path("/var/lib/snapd/desktop/applications/spotify_spotify.desktop")
LANCADOR = "applications/spotify_spotify.desktop"

BREEZE = Path("/usr/share/icons/breeze-dark")

# Smaller than this, folders become line icons, like in the sidebar.
MENOR_PASTA = 32
# FollowsColorScheme also applies to inherited icons. The sizes are Breeze's, so nothing
# changes size when you switch themes.
INDICE = """[Icon Theme]
Name=Gratia Plena
Comment=Ícones em camadas de azul e prata
Inherits=breeze-dark
Example=folder
FollowsColorScheme=true
DisplayDepth=32
DesktopDefault=48
DesktopSizes=16,22,32,48,64,128,256
ToolbarDefault=22
ToolbarSizes=16,22,32,48
MainToolbarDefault=22
MainToolbarSizes=16,22,32,48
SmallDefault=16
SmallSizes=16,22,32,48
PanelDefault=48
PanelSizes=16,22,32,48,64,128,256
DialogDefault=32
DialogSizes=16,22,32,48,64,128,256
Directories=linha/scalable,linha-lugares/scalable,apps/scalable,places/scalable{mais_pastas}
ScaledDirectories=linha-lugares/scalable@2x,linha-lugares/scalable@3x{ampliadas}

[apps/scalable]
Size=48
MinSize=16
MaxSize=512
Type=Scalable
Context=Applications

[places/scalable]
Size=64
MinSize={menor_pasta}
MaxSize=512
Type=Scalable
Context=Places

[linha/scalable]
Size=22
MinSize=8
MaxSize=512
Type=Scalable
Context=Actions

[linha-lugares/scalable]
Size=22
MinSize=8
MaxSize={maior_linha}
Type=Scalable
Context=Places

[linha-lugares/scalable@2x]
Size=22
Scale=2
MinSize=8
MaxSize={maior_linha}
Type=Scalable
Context=Places

[linha-lugares/scalable@3x]
Size=22
Scale=3
MinSize=8
MaxSize={maior_linha}
Type=Scalable
Context=Places
{mais_secoes}"""

AVISO = """Ícones que vieram do Breeze

Os arquivos das pastas abaixo são cópias, sem alterações, do tema Breeze Dark
do KDE (pacote breeze-icon-theme), em /usr/share/icons/breeze-dark.
Copyright (C) 2014 Uri Herrera e outros. Licença: GNU LGPL, versão 3 ou, à sua
escolha, qualquer versão posterior. O texto do projeto está em
/usr/share/licenses/breeze-icon-theme/ e a licença em
https://www.gnu.org/licenses/lgpl-3.0.html

{pastas}

As pastas apps/scalable e places/scalable são desenhos do Gratia Plena.
"""

# drawing -> names apps ask for (RPM, Flatpak and Snap)
APPS = {
    "firefox": ["firefox", "org.mozilla.firefox"],
    "vscode": ["vscode", "com.visualstudio.code", "code"],
    "spotify": ["com.spotify.Client", "spotify", "spotify-client",
                "rocks.spotifast.Spotifast"],
    "discord": ["discord", "com.discordapp.Discord"],
    "arquivos": ["org.kde.dolphin", "system-file-manager"],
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
LUGARES = {
    # inode-directory is what Dolphin calls a regular folder
    "arquivos": ["folder", "inode-directory", "user-home"],
    "lixeira": ["user-trash", "user-trash-full"],
    "documentos": ["folder-documents"],
    "downloads": ["folder-download", "folder-downloads"],
    "musica": ["folder-music"],
    "imagens": ["folder-pictures"],
    "videos": ["folder-videos"],
    "modelos": ["folder-templates"],
    "publico": ["folder-public", "folder-publicshare"],
    "area": ["user-desktop"],
}

NOMES_LUGARES = {nome for nomes in LUGARES.values() for nome in nomes}
NOMES = (NOMES_LUGARES | {nome for nomes in APPS.values() for nome in nomes}
         | set(icones_de_linha.NOMES) | set(icones_de_linha.NOMES_LUGARES))
# Places that are ours, but still Breeze's when small.
SEM_LINHA = NOMES_LUGARES - set(icones_de_linha.NOMES_LUGARES)


def gerar(tons: dict, destino: Path, spotify: Path = SPOTIFY_DO_SNAP,
          breeze: Path = BREEZE) -> Path:
    """Writes the theme and the Spotify launcher to the destination, returns the theme folder."""
    cor = {nome: f"#{valor}" for nome, valor in tons.items()}
    prontos = desenhos_dos_icones.desenhos(cor)
    tema = destino / TEMA
    for pasta, apelidos in (("apps", APPS), ("places", LUGARES)):
        escalavel = tema / pasta / "scalable"
        escalavel.mkdir(parents=True, exist_ok=True)
        for desenho, nomes in apelidos.items():
            texto = desenhos_dos_icones.svg(prontos[desenho], cor)
            for nome in nomes:
                (escalavel / f"{nome}.svg").write_text(texto, encoding="utf-8")
    linhas = icones_de_linha.desenhos(tons)
    for pasta, nomes in (("linha/scalable", icones_de_linha.NOMES),
                         *((f"linha-lugares/scalable{escala}", icones_de_linha.NOMES_LUGARES)
                           for escala in ("", "@2x", "@3x"))):
        (tema / pasta).mkdir(parents=True, exist_ok=True)
        for nome, desenho in nomes.items():
            (tema / pasta / f"{nome}.svg").write_text(linhas[desenho], encoding="utf-8")
    comuns, ampliadas = _repetir_do_breeze(breeze, tema)
    secoes = comuns | ampliadas
    (tema / "index.theme").write_text(INDICE.format(
        menor_pasta=MENOR_PASTA,
        mais_pastas="".join(f",{pasta}" for pasta in comuns),
        maior_linha=MENOR_PASTA - 1,
        ampliadas="".join(f",{pasta}" for pasta in ampliadas),
        mais_secoes="".join(f"\n[{pasta}]\n{texto}" for pasta, texto in secoes.items())),
        encoding="utf-8")
    (tema / "AVISO.txt").write_text(
        AVISO.format(pastas="\n".join(f"  {pasta}" for pasta in sorted(secoes))),
        encoding="utf-8")
    _lancador(spotify, destino / LANCADOR)
    return tema


def _repetir_do_breeze(breeze: Path, tema: Path) -> list[dict[str, str]]:
    """Copies the Breeze icons that ours would hide.

    Returns folder -> index section: regular ones first, then the scaled ones (@2x and @3x).
    Without those, at 125% scale or more, the sidebar would get the colorful folders.
    """
    indice = configparser.ConfigParser(interpolation=None)
    indice.optionxform = str
    indice.read_string((breeze / "index.theme").read_text(encoding="utf-8"))
    return [{pasta: "".join(f"{chave}={valor}\n" for chave, valor in indice[pasta].items())
             for pasta in indice["Icon Theme"][lista].split(",")
             if _repetir_pasta(breeze / pasta, tema / pasta, indice[pasta])}
            for lista in ("Directories", "ScaledDirectories")]


def _repetir_pasta(origem: Path, copia: Path, secao) -> bool:
    """Copies whatever is needed from a Breeze folder. False: there was nothing to copy."""
    pequena = int(secao.get("MaxSize", secao["Size"])) < MENOR_PASTA
    icones = [icone for icone in origem.glob("*.svg")
              if _escondido(icone.stem) or (pequena and icone.stem in SEM_LINHA)]
    if icones:
        copia.mkdir(parents=True, exist_ok=True)
    for icone in icones:
        shutil.copyfile(icone, copia / icone.name)
    return bool(icones)


def _escondido(nome: str) -> bool:
    """Not ours, but turns into one of our names once it loses what comes after a hyphen."""
    partes = nome.split("-")
    return nome not in NOMES and any(
        "-".join(partes[:n]) in NOMES for n in range(1, len(partes)))


def _lancador(origem: Path, copia: Path) -> None:
    """Spotify's launcher (Snap) with the icon swapped. No Snap, nothing written."""
    try:
        texto = origem.read_bytes()
    except FileNotFoundError:
        return
    copia.parent.mkdir(parents=True, exist_ok=True)
    copia.write_bytes(re.sub(rb"(?m)^Icon=.*$", f"Icon={APPS['spotify'][0]}".encode(),
                             texto, count=1))
