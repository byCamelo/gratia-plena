"""Little SVG pieces shared by the Plasma frames and the window decorations.

Both find each piece by id and measure it by its own box, so everything uses absolute
coordinates, no transforms.
"""


def canto(pos, x, y, w, h, raio, fundo, opacidade=None) -> str:
    """A corner piece, rounded only on the outer side."""
    d = _contorno(pos, x, y, w, h, raio)
    return f'<path d="{d}" fill="{fundo}"{_opacidade(opacidade)}/>'


def filete_canto(pos, x, y, w, h, raio, fundo, opacidade=None) -> str:
    """The 1 px line that follows the corner's curve without covering the middle."""
    d = (_contorno(pos, x, y, w, h, raio) + " "
         + _contorno(pos, *recuar(pos, x, y, w, h), raio - 1))
    return f'<path d="{d}" fill="{fundo}" fill-rule="evenodd"{_opacidade(opacidade)}/>'


def _contorno(pos, x, y, w, h, raio) -> str:
    # Draws the top left corner and mirrors it for the others.
    esquerda, topo = pos.endswith("left"), pos.startswith("top")
    fx, dx = (x, 1) if esquerda else (x + w, -1)
    fy, dy = (y, 1) if topo else (y + h, -1)
    giro = 1 if esquerda == topo else 0
    return (f"M {fx + dx * w},{fy} V {fy + dy * h} H {fx} V {fy + dy * raio} "
            f"A {raio} {raio} 0 0 {giro} {fx + dx * raio},{fy} Z")


def recuar(pos, x, y, w, h):
    """The corner's box minus 1 px on the outer sides, where the border goes."""
    return (x + pos.endswith("left"), y + pos.startswith("top"), w - 1, h - 1)


def filete(pos, x, y, w, h):
    """The 1 px line on the outer side of a border piece."""
    return {"top": (x, y, w, 1), "bottom": (x, y + h - 1, w, 1),
            "left": (x, y, 1, h), "right": (x + w - 1, y, 1, h)}[pos]


def gradiente(tipo, nome, geometria, paradas) -> str:
    atributos = " ".join(f'{c}="{v}"' for c, v in geometria.items())
    stops = "".join(
        f'<stop offset="{pos}" stop-color="{tom}" stop-opacity="{opacidade}"/>'
        for pos, tom, opacidade in paradas)
    return (f'<{tipo} id="{nome}" gradientUnits="userSpaceOnUse" {atributos}>'
            f"{stops}</{tipo}>")


def _opacidade(valor) -> str:
    return "" if valor is None else f' fill-opacity="{valor}"'


def rect(x, y, w, h, fundo, opacidade=None, raio=None) -> str:
    arredondado = "" if raio is None else f' rx="{raio}"'
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}"{arredondado} '
            f'fill="{fundo}"{_opacidade(opacidade)}/>')


def peca(nome: str, formas: list) -> str:
    """Puts the id on the shape, or on a group if the piece has more than one."""
    if len(formas) == 1:
        return formas[0].replace(" ", f' id="{nome}" ', 1)
    return f'<g id="{nome}">{"".join(formas)}</g>'


def documento(largura: int, altura: int, pecas: list, definicoes: list = ()) -> str:
    corpo = "\n".join([*definicoes, *pecas])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" '
            f'height="{altura}">\n{corpo}\n</svg>\n')
