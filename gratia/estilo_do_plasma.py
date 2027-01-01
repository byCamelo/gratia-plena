"""The Plasma style (desktoptheme): panel, popups, tooltips and tasks.

Plasma builds every frame from nine pieces, finds them by id and measures each one by its
own box. So everything here uses absolute coordinates, no transforms, and even invisible
pieces need a size.
"""

import json
from pathlib import Path

from gratia import controles, esquema_de_cores
from gratia.pecas_svg import (canto, documento, filete, filete_canto, gradiente, peca,
                               recuar, rect)

ID = "gratiaplena"
# Changed an SVG? Bump this. Plasma caches the drawings and only rereads on a new version.
VERSAO = "2.6"
LADOS = ["top", "bottom", "left", "right"]

# Frames are drawn at 40x40, the size of a panel button.
TAM = 40

PLASMARC = """[AdaptiveTransparency]
enabled=false

[BlurBehindEffect]
enabled=true
"""

# You only see a hint of what's behind it. Over a white window the blur isn't enough to keep the
# icons readable, so the glass itself has to be dark.
OPACIDADE_BARRA = 0.8
OPACIDADE_POPUP = 0.84
OPACIDADE_MENU = 0.9

SOMBRA = 16
SOMBRA_POPUP = 28
# (position in the gradient, opacity), from the window outwards
PARADAS_SOMBRA = [(0, 0.5), (0.35, 0.24), (0.7, 0.07), (1, 0)]

# 40 px button minus 7 on each side = 26 px icon
MARGEM_TAREFA = 7

# state -> (stroke width, color)
TRACOS = {
    "focus": (14, "indicador"),
    "focus-hover": (14, "indicador"),
    "normal": (6, "prata_apagada"),
    "minimized": (4, "prata_apagada"),
}
# state -> opacity of the royal gradient, top and bottom
GRADIENTES = {"focus": (0.08, 0.36), "focus-hover": (0.16, 0.46)}
# Without focus-hover, the active app would use hover under the mouse and lose its line.
ESTADOS = ["normal", "hover", "focus", "minimized", "attention", "progress",
           "focus-hover"]
CANTOS = ("topleft", "topright", "bottomleft", "bottomright")


def gerar(tons: dict, destino: Path) -> Path:
    """Writes desktoptheme/gratiaplena to the destination and returns the theme folder."""
    tema = destino / "desktoptheme" / ID
    cor = {nome: f"#{valor}" for nome, valor in tons.items()}

    arquivos = {
        "metadata.json": json.dumps(
            {"KPlugin": {"Id": ID, "Name": "Gratia Plena", "Version": VERSAO},
             "X-Plasma-API": "5.0"}, indent=4) + "\n",
        "plasmarc": PLASMARC,
        # The glass. Plasma only looks in translucent/ while KWin's blur is working. Without blur
        # it
        # uses the three below, which are opaque so you can actually read things.
        # (Plasma 6.8 doesn't even look at opaque/ anymore.)
        "translucent/widgets/panel-background.svg": _barra(cor, OPACIDADE_BARRA),
        "translucent/dialogs/background.svg": _popup(cor, 18, 10, OPACIDADE_POPUP),
        "translucent/widgets/tooltip.svg": _popup(cor, 12, 6, OPACIDADE_POPUP),
        "widgets/panel-background.svg": _barra(cor),
        "dialogs/background.svg": _popup(cor, 18, 10),
        "widgets/tooltip.svg": _popup(cor, 12, 6),
        "widgets/tasks.svg": _tarefas(cor),
        # The panel and the tooltips ask for these paths by name.
        "solid/widgets/panel-background.svg": _barra(cor),
        # Plasma calls this one "solid", but only uses it on request. Our menu is the one asking:
        # it
        # has the prayers in the background, so it's less see-through than the popups.
        # It can also show up on a panel set to "Opaque", in its tray and widgets. Those will
        # just
        # look like the menu.
        "solid/dialogs/background.svg": _popup(cor, 18, 10, OPACIDADE_MENU),
        "solid/widgets/tooltip.svg": _popup(cor, 12, 6),
        **controles.gerar(cor),
    }
    for nome, texto in arquivos.items():
        arquivo = tema / nome
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(texto, encoding="utf-8")

    esquema_de_cores.gerar(tons, tema).replace(tema / "colors")
    return tema


def _barra(cor: dict, opacidade=None) -> str:
    """The floating panel: rounded corners, a silver hairline and a shadow."""
    raio = 14
    pecas = []
    for pos, x, y, w, h in _grade(0, 0, raio, raio):
        if pos in CANTOS:
            formas = [canto(pos, x, y, w, h, raio, cor["obsidian"], opacidade),
                      filete_canto(pos, x, y, w, h, raio, cor["silver"], 0.25)]
        else:
            formas = [rect(x, y, w, h, cor["obsidian"], opacidade=opacidade)]
            if pos != "center":
                formas.append(rect(*filete(pos, x, y, w, h), cor["silver"],
                                   opacidade=0.25))
        pecas.append(peca(pos, formas))
    pecas += _mascara(50, 0, raio, cor)
    pecas += _margens("", 100, 0, 4, cor)
    pecas += _sombra(0, 50, raio, cor)
    pecas += _margens("shadow-", 100, 50, SOMBRA, cor)
    # "thick" is the gap the panel leaves around the widgets.
    pecas.append(peca("thick-center", [rect(100, 80, 32, 32, cor["obsidian"])]))
    pecas += _margens("thick-", 100, 120, 6, cor)
    return documento(160, 320, pecas)


def _popup(cor: dict, raio: int, margem: int, opacidade=None) -> str:
    """Popups and tooltips: same glass as the panel, rounded corners and a longer shadow."""
    pecas = controles.quadro("", 0, 0, cor, raio=raio, fundo=cor["obsidian"],
                             opacidade=opacidade, borda=cor["silver"], borda_op=0.16)
    pecas += _mascara(50, 0, raio, cor)
    pecas += _margens("", 100, 0, margem, cor)
    pecas += _sombra(0, 50, raio, cor, SOMBRA_POPUP)
    pecas += _margens("shadow-", 160, 50, SOMBRA_POPUP, cor)
    return documento(320, 320, pecas)


def _tarefas(cor: dict) -> str:
    """Task buttons: one 40x40 frame per state."""
    definicoes = []
    # Without this Plasma repeats the borders and the lines come out doubled.
    pecas = [_invisivel("hint-stretch-borders", 0, 0, 1, cor)]
    for i, estado in enumerate(ESTADOS):
        oy = 10 + i * 50
        # The dot is 5 px and the border only 4, so it doesn't fit.
        base = 5 if estado == "attention" else 4
        fundo, opacidade = None, None
        if estado == "hover":
            fundo = cor["noite"]
        elif estado == "progress":
            fundo, opacidade = cor["imperial"], 0.6
        elif estado in GRADIENTES:
            topo, fim = GRADIENTES[estado]
            nome = f"fundo-{estado}"
            definicoes.append(gradiente(
                "linearGradient", nome, {"x1": 0, "y1": oy, "x2": 0, "y2": oy + TAM},
                [(0, cor["royal"], topo), (1, cor["royal"], fim)]))
            fundo = f"url(#{nome})"

        for pos, x, y, w, h in _grade(0, oy, 4, base):
            if fundo is None:
                formas = [rect(x, y, w, h, cor["void"], opacidade=0)]
            elif pos in CANTOS:
                formas = [canto(pos, x, y, w, h, 4, fundo, opacidade)]
            else:
                formas = [rect(x, y, w, h, fundo, opacidade=opacidade)]
            if pos == "bottom" and estado in TRACOS:
                largura, tom = TRACOS[estado]
                formas.append(rect((TAM - largura) // 2, oy + 37, largura, 2,
                                   cor[tom], raio=1))
            if pos == "bottom" and estado == "attention":
                formas.append(f'<circle cx="{TAM / 2:g}" cy="{oy + 37.5:g}" '
                              f'r="2.5" fill="{cor["aviso"]}"/>')
            pecas.append(peca(f"{estado}-{pos}", formas))
        # Every state repeats the margins, otherwise the icon keeps changing size.
        pecas += _margens(f"{estado}-", 50, oy, MARGEM_TAREFA, cor)

    # The "+" on window groups.
    for i, lado in enumerate(LADOS):
        x = 100 + i * 10
        pecas.append(peca(f"group-expander-{lado}", [
            f'<circle cx="{x + 3.5:g}" cy="3.5" r="3.5" fill="{cor["obsidian"]}"/>',
            rect(x + 1, 3, 5, 1, cor["silver"]),
            rect(x + 3, 1, 1, 5, cor["silver"]),
        ]))
    return documento(160, 10 + len(ESTADOS) * 50, pecas, definicoes)


def _grade(x: int, y: int, borda: int, base: int):
    """The nine pieces of a 40x40 frame: (position, x, y, width, height)."""
    colunas = [("left", x, borda), ("", x + borda, TAM - 2 * borda),
               ("right", x + TAM - borda, borda)]
    linhas = [("top", y, borda), ("", y + borda, TAM - borda - base),
              ("bottom", y + TAM - base, base)]
    for linha, py, h in linhas:
        for coluna, px, w in colunas:
            yield linha + coluna or "center", px, py, w, h


def _mascara(x: int, y: int, raio: int, cor: dict) -> list:
    """Nine "mask-" pieces: where KWin blurs.

    KWin cuts the blur in whole pixels, with no smoothing, so on the curve it would leak out of
    the frame in little steps. That's why the outline is 1 px smaller than the frame, and the
    invisible rectangle keeps each piece at its real size.
    """
    pecas = []
    for pos, px, py, w, h in _grade(x, y, raio, raio):
        if pos in CANTOS:
            forma = canto(pos, *recuar(pos, px, py, w, h), raio - 1, cor["void"])
        else:
            forma = rect(px + (pos == "left"), py + (pos == "top"),
                         w - (pos in ("left", "right")), h - (pos in ("top", "bottom")),
                         cor["void"])
        pecas.append(peca(f"mask-{pos}", [rect(px, py, w, h, cor["void"], opacidade=0), forma]))
    return pecas


def _sombra(x: int, y: int, raio: int, cor: dict, s: int = SOMBRA) -> list:
    """Nine "shadow-" pieces that fade from the window outwards.

    The corner pieces are bigger than the margin and go under the frame, up to where its curve
    starts. Without that, each corner had a little bright triangle with no shadow.
    """
    miolo, c = 32, s + raio
    paradas = [(pos, cor["void"], opacidade) for pos, opacidade in PARADAS_SOMBRA]
    # On the corners, the same fade starts at the curve. Before it there's nothing, or the
    # shadow would darken the glass. It starts 1 px inside, so no gap shows up.
    dentro = round((raio - 1) / c, 4)
    paradas_canto = [(0, cor["void"], 0), (dentro, cor["void"], 0)] + [
        (round((raio + pos * s) / c, 4) if pos else dentro, cor["void"], opacidade)
        for pos, opacidade in PARADAS_SOMBRA]
    colunas = [("left", x, c), ("", x + c, miolo), ("right", x + c + miolo, c)]
    linhas = [("top", y, c), ("", y + c, miolo), ("bottom", y + c + miolo, c)]
    pecas = []
    for linha, py, h in linhas:
        for coluna, px, w in colunas:
            pos = linha + coluna or "center"
            if pos == "center":
                pecas.append(peca("shadow-center",
                                  [rect(px, py, w, h, cor["void"], opacidade=0)]))
                continue
            # KWin lines the pieces up by their size, so the sides are as thick as the corners,
            # but the part that would go under the frame stays empty.
            caixa = rect(px, py, w, h, cor["void"], opacidade=0)
            visivel = [px, py, w, h]
            if pos in ("top", "bottom"):
                visivel[1::2] = py + (raio if pos == "bottom" else 0), s
            elif pos in ("left", "right"):
                visivel[::2] = px + (raio if pos == "right" else 0), s
            vx, vy, vw, vh = visivel
            # The point of the piece touching the window, and which way is out.
            jx = vx + vw if coluna == "left" else vx
            jy = vy + vh if linha == "top" else vy
            fx = {"left": -s, "right": s, "": 0}[coluna]
            fy = {"top": -s, "bottom": s, "": 0}[linha]
            nome = f"sombra-{pos}"
            if pos in CANTOS:
                tipo, geometria = "radialGradient", {"cx": jx, "cy": jy, "r": c}
            else:
                tipo = "linearGradient"
                geometria = {"x1": jx, "y1": jy, "x2": jx + fx, "y2": jy + fy}
            pecas.append(gradiente(tipo, nome, geometria,
                                   paradas_canto if pos in CANTOS else paradas))
            sombra = rect(*visivel, f"url(#{nome})")
            pecas.append(peca(f"shadow-{pos}", [sombra] if pos in CANTOS else [caixa, sombra]))
    return pecas


def _margens(prefixo: str, x: int, y: int, tamanho: int, cor: dict) -> list:
    """The four hint-*-margin: Plasma reads the margin from the element's size."""
    return [_invisivel(f"{prefixo}hint-{lado}-margin", x + i * (tamanho + 2), y,
                       tamanho, cor)
            for i, lado in enumerate(LADOS)]


def _invisivel(nome, x, y, tamanho, cor) -> str:
    return peca(nome, [rect(x, y, tamanho, tamanho, cor["void"], opacidade=0)])
