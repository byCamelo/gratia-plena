"""The wallpapers: puts together the plugin with the QML from tema/wallpaper and the two
photos, one for the desktop and one for the lock screen.
"""

import json
import shutil
from pathlib import Path

from gratia import estilo_do_plasma, liturgia, paleta

ID = estilo_do_plasma.ID
FONTE = paleta.RAIZ / "tema" / "wallpaper"
DOLOROSA = paleta.RAIZ / "tema" / "dolorosa"
IGREJA = paleta.RAIZ / "tema" / "igreja" / "igreja.webp"
# The desktop photo, the map of where the haze is and the compiled light effect. Changed
# luz.frag? Compile it again:
# qsb-qt6 --qt6 -o luz.frag.qsb luz.frag
DA_DOLOROSA = {"dolorosa.webp": "dolorosa.webp", "mapa.webp": "dolorosa-mapa.webp",
               "luz.frag.qsb": "dolorosa-luz.frag.qsb"}

# What the QML needs from the palette.
CORES = ("void", "silver", "ouro")

METADATA = {
    "KPackageStructure": "Plasma/Wallpaper",
    "KPlugin": {
        "Id": ID,
        "Name": "Gratia Plena",
        "Description": "A Dolorosa na área de trabalho, com o evangelho do dia, e uma igreja no bloqueio, no tom de cada hora",
        "Icon": "preferences-desktop-wallpaper",
        "Version": estilo_do_plasma.VERSAO,
    },
}


def gerar(tons: dict, destino: Path) -> Path:
    """Writes the plugin to plasma/wallpapers in the destination, returns the package folder."""
    pacote = destino / "plasma" / "wallpapers" / ID
    contents = pacote / "contents"
    shutil.copytree(FONTE / "contents", contents, dirs_exist_ok=True)
    (contents / "images").mkdir(exist_ok=True)
    for arquivo, nome in DA_DOLOROSA.items():
        shutil.copyfile(DOLOROSA / arquivo, contents / "images" / nome)
    shutil.copyfile(IGREJA, contents / "images" / IGREJA.name)
    liturgia.gerar(contents)
    (contents / "ui" / "cores.js").write_text(
        paleta.em_javascript(tons, CORES), encoding="utf-8")
    (pacote / "metadata.json").write_text(
        json.dumps(METADATA, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
    return pacote
