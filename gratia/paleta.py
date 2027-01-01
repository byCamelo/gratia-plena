"""Reads the palette, converts colors and measures contrast."""

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def carregar(caminho: Path = RAIZ / "paleta.json") -> dict[str, str]:
    """Returns the named colors, as RRGGBB."""
    return json.loads(caminho.read_text(encoding="utf-8"))


def rgb(hex: str) -> tuple[int, int, int]:
    return tuple(bytes.fromhex(hex))


def contraste(a: str, b: str) -> float:
    """Contrast between two colors, the WCAG 2 way."""
    clara, escura = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (clara + 0.05) / (escura + 0.05)


def _luminancia(hex: str) -> float:
    canais = [c / 255 for c in rgb(hex)]
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
               for c in canais]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def em_javascript(tons: dict, nomes: tuple[str, ...]) -> str:
    """These colors as a JavaScript library, since QML can't read JSON on the fly."""
    # "void" is a reserved word in JavaScript, hence the "_".
    return (".pragma library\n// Made by gerar.py from paleta.json.\n"
            + "".join(f'var {"void_" if nome == "void" else nome} = "#{tons[nome]}";\n'
                      for nome in nomes))
