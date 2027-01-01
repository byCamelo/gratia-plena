"""The animations: a KWin effect that gives menus and windows the same gesture.

It replaces fadingpopups, scale, squash and maximize. The auto-hiding panel, the calendar,
the app menu and KRunner still slide with slidingpopups: a scripted effect can't tell which
side they come from, nor clip them at the panel's edge. I only changed its opening time.

Note: KWin's reconfigure doesn't turn effects on or off in a running session. To see it
right away, besides writing CONFIG you have to call loadEffect, unloadEffect and
reconfigureEffect on org.kde.kwin.Effects.
"""

import shutil
from pathlib import Path

from gratia import paleta

ID = "gratiaplena_movimento"
PACOTE = f"kwin/effects/{ID}"
SUBSTITUIDOS = ["fadingpopups", "scale", "squash", "maximize"]

# (file, groups, key, value), applied by the installer
CONFIG: list[tuple[str, list[str], str, str]] = [
    ("kdeglobals", ["KDE"], "AnimationDurationFactor", "1.25"),
    ("kwinrc", ["Plugins"], f"{ID}Enabled", "true"),
    *(("kwinrc", ["Plugins"], f"{nome}Enabled", "false") for nome in SUBSTITUIDOS),
    # In milliseconds, before the factor. KWin uses 200 for both opening and closing; I left
    # closing like that, a tiny bit faster than opening.
    ("kwinrc", ["Effect-slidingpopups"], "SlideInTime", "260"),
]


def gerar(tons: dict, destino: Path) -> Path:
    """Copies the effect to the destination and returns the package folder.

    Nothing here uses colors; tons is only there so every generator looks the same.
    """
    pacote = destino / PACOTE
    if pacote.exists():
        shutil.rmtree(pacote)
    shutil.copytree(paleta.RAIZ / "tema" / "movimento", pacote)
    return pacote
