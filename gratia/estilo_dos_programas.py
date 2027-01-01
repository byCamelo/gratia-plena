"""The look of buttons, lists and fields inside programs: a style for Union, the style engine
that comes with Plasma. It's CSS on top of Breeze's (tema/union): what I didn't think of still
works, and whatever a Plasma update adds to Breeze comes along by itself.
"""

import re
import shutil
from pathlib import Path

from gratia import paleta

ID = "gratiaplena"
FONTE = paleta.RAIZ / "tema" / "union"
# Only System Settings uses it. Each KDE program reads its own file before the general one, so
# this reaches Settings no matter where you open it from, and nothing else.
CONFIG = [
    ("systemsettingsrc", ["KDE"], "widgetStyle", "Union"),
    ("systemsettingsrc", ["KDE"], "unionStyle", ID),
]
BREEZE = Path("/usr/share/union/styles/breeze/contents/css")


def disponivel(breeze: Path = BREEZE) -> bool:
    """Whether this computer has Union, with the Breeze we build on."""
    return (breeze / "style.css").is_file()


def gerar(destino: Path, breeze: Path = BREEZE) -> Path | None:
    """Writes the style to union/styles in the destination, returns its folder.

    Without Union on this computer there's nothing to build on, so it returns None.
    """
    if not disponivel(breeze):
        return None
    pasta = destino / "union" / "styles" / ID
    shutil.copytree(FONTE, pasta, dirs_exist_ok=True)
    (pasta / "contents" / "css" / "style.css").write_text(_lista(breeze), encoding="utf-8")
    return pasta


def _lista(breeze: Path) -> str:
    """Breeze's imports, by full path. My variables go before Breeze's, because in Union the
    first value a variable gets is the one that stays. The rest of mine goes last.
    """
    linhas = ["/* Made by gerar.py from Breeze's style.css. */"]
    for arquivo in re.findall(r'@import "([^"]+)"', (breeze / "style.css").read_text("utf-8")):
        if arquivo == "variables.css":
            linhas.append('@import "variaveis.css";')
        linhas.append(f'@import "{breeze / arquivo}";')
    return "\n".join([*linhas, '@import "gratia.css";']) + "\n"
