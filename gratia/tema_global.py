"""The global theme: the package Plasma lists, the menu icon, the wallpaper and the script
that sets up the panel.
"""

import json
import shutil
from pathlib import Path

from gratia import desenhos_dos_icones, icones, janelas, paleta, estilo_do_plasma

ID = estilo_do_plasma.ID
ESQUEMA = "GratiaPlena"
DECORACAO = {
    "library": "org.kde.kwin.aurorae.v2",
    "theme": f"__aurorae__svg__{janelas.NOME}",
}
WALLPAPER = "wallpapers/GratiaPlena/sexta.jpg"
ICONE_DO_MENU = "icons/hicolor/scalable/apps/gratia-plena-menu.svg"
ICONE_DA_AREA = "icons/hicolor/scalable/apps/gratia-plena-area.svg"

# (file, group) -> keys the global theme sets. The splash screen is left out on purpose:
# everyone keeps their own.
PADROES = {
    ("kdeglobals", "KDE"): {"widgetStyle": "Breeze"},
    ("kdeglobals", "General"): {"ColorScheme": ESQUEMA},
    ("kdeglobals", "Icons"): {"Theme": icones.NOME},
    ("plasmarc", "Theme"): {"name": ID},
    ("kcminputrc", "Mouse"): {"cursorTheme": "breeze_cursors"},
    ("kwinrc", "org.kde.kdecoration2"): DECORACAO,
}

METADATA = {
    "KPackageStructure": "Plasma/LookAndFeel",
    "KPlugin": {
        "Id": ID,
        "Name": "Gratia Plena",
        "Description": "Tema sacro e gótico em azul mariano e prata",
        "Version": estilo_do_plasma.VERSAO,
    },
}


def gerar(tons: dict, destino: Path) -> Path:
    """Writes the global theme to the destination and returns the package folder.

    barra.js sits loose in the root because it gets executed, not installed. The only color it
    takes is the silver for the show desktop button.
    """
    pacote = destino / "plasma" / "look-and-feel" / ID
    contents = pacote / "contents"
    contents.mkdir(parents=True, exist_ok=True)
    (pacote / "metadata.json").write_text(
        json.dumps(METADATA, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
    (contents / "defaults").write_text(_padroes(), encoding="utf-8")

    copias = {
        "tema/previa_do_tema.png": contents / "previews" / "preview.png",
        "tema/wallpaper_parado.jpg": destino / WALLPAPER,
    }
    for origem, copia in copias.items():
        copia.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(paleta.RAIZ / origem, copia)
    cor = {nome: f"#{valor}" for nome, valor in tons.items()}
    (destino / ICONE_DO_MENU).parent.mkdir(parents=True, exist_ok=True)
    (destino / ICONE_DO_MENU).write_text(
        desenhos_dos_icones.svg(desenhos_dos_icones.desenhos(cor)["menu"], cor), encoding="utf-8")
    area = (paleta.RAIZ / "tema" / "icone_mostrar_area.svg").read_text(encoding="utf-8")
    (destino / ICONE_DA_AREA).write_text(
        area.replace("@silver@", f"#{tons['silver']}"), encoding="utf-8")
    # On a fresh install, the panel and the player's panel are born together.
    (destino / "barra.js").write_text("\n".join(
        (paleta.RAIZ / "tema" / nome).read_text(encoding="utf-8")
        for nome in ("barra.js", "painel_do_player.js")), encoding="utf-8")
    return pacote


def _padroes() -> str:
    return "\n".join(
        f"[{arquivo}][{grupo}]\n" + "".join(f"{c}={v}\n" for c, v in chaves.items())
        for (arquivo, grupo), chaves in PADROES.items())
