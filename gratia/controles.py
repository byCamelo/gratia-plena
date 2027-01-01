"""What goes inside Plasma's popups: buttons, fields, tabs, selection, sliders and switches.
The idea is to keep it light: clear glass, blue only as a highlight, rounded corners.
"""

from gratia.pecas_svg import canto, documento, filete, filete_canto, gradiente, peca, rect

CANTOS = ("topleft", "topright", "bottomleft", "bottomright")
LADOS = ("top", "bottom", "left", "right")
RAIO = 9
TAM = 40


def gerar(cor: dict) -> dict[str, str]:
    """Returns {path in the theme: SVG}."""
    return {f"widgets/{nome}.svg": desenho(cor) for nome, desenho in {
        "viewitem": _selecao, "listitem": _lista, "button": _botao,
        "lineedit": _campo, "tabbar": _abas, "slider": _regua,
        "switch": _chave, "scrollbar": _rolagem, "bar_meter_horizontal": _medidor,
        "plasmoidheading": _cabecalho, "frame": _moldura, "line": _linha,
    }.items()}


def quadro(prefixo: str, x: int, y: int, cor: dict, raio=RAIO, fundo=None, opacidade=None,
           borda=None, borda_op=None, margem=None, tam=TAM) -> list:
    """Nine pieces with id "<prefix>-<position>" and, if asked, the margins too."""
    pecas = []
    for pos, px, py, w, h in grade(x, y, raio, tam):
        formas = []
        if pos in CANTOS:
            if fundo:
                formas.append(canto(pos, px, py, w, h, raio, fundo, opacidade))
            if borda:
                formas.append(filete_canto(pos, px, py, w, h, raio, borda, borda_op))
        else:
            if fundo:
                formas.append(rect(px, py, w, h, fundo, opacidade=opacidade))
            if borda and pos != "center":
                formas.append(rect(*filete(pos, px, py, w, h), borda, opacidade=borda_op))
        if not fundo:
            # Nothing shows up, but the piece has to exist at the right size.
            formas.append(rect(px, py, w, h, cor["void"], opacidade=0))
        pecas.append(peca(f"{prefixo}-{pos}" if prefixo else pos, formas))
    if margem is not None:
        pecas += margens(f"{prefixo}-" if prefixo else "", x + tam + 10, y, margem, cor)
    return pecas


def grade(x, y, borda, tam=TAM):
    """The nine positions of a frame: (position, x, y, width, height)."""
    meio = tam - 2 * borda
    colunas = [("left", x, borda), ("", x + borda, meio), ("right", x + tam - borda, borda)]
    linhas = [("top", y, borda), ("", y + borda, meio), ("bottom", y + tam - borda, borda)]
    for linha, py, h in linhas:
        for coluna, px, w in colunas:
            yield linha + coluna or "center", px, py, w, h


def margens(prefixo, x, y, tamanho, cor, tipo="margin") -> list:
    """The four hint-*: a single size, or (vertical, horizontal)."""
    v, h = tamanho if isinstance(tamanho, tuple) else (tamanho, tamanho)
    # Plasma ignores a zero-sized hint and uses the corner's thickness instead. Gotcha.
    v, h = max(v, 0.01), max(h, 0.01)
    return [invisivel(f"{prefixo}hint-{lado}-{tipo}", x + i * 24, y,
                      *((2, v) if lado in ("top", "bottom") else (h, 2)), cor)
            for i, lado in enumerate(LADOS)]


def invisivel(nome, x, y, w, h, cor) -> str:
    return peca(nome, [rect(x, y, w, h, cor["void"], opacidade=0)])


def _folha(quadros: list, cor: dict, extras=(), definicoes=(), esticar=True) -> str:
    """Stacks the frames, one every 60 px. Each one is (prefix, options)."""
    pecas = [invisivel("hint-stretch-borders", 200, 0, 1, 1, cor)] if esticar else []
    for i, (prefixo, opcoes) in enumerate(quadros):
        pecas += quadro(prefixo, 0, i * 60, cor, **opcoes)
    altura = max(60 * len(quadros), 120)
    return documento(240, altura, pecas + list(extras), definicoes)


# How the light fades, from the center out: slowly at first and slowly at the end, so there's no
# ring where it stops.
QUEDA = ((0, 1), (.2, .9), (.35, .72), (.5, .5), (.65, .28), (.8, .1), (.9, .03), (1, 0))


def luz(nome, x, y, cor, forca, raio=TAM / 2):
    """A soft round light in the middle of a frame, gone before it reaches the edge."""
    return gradiente("radialGradient", nome,
                     {"cx": x + TAM / 2, "cy": y + TAM / 2, "r": raio},
                     [(pos, cor["icone_cobalto_claro"], round(forca * parte, 3))
                      for pos, parte in QUEDA])


def _realce(cor, nome, y, topo, base):
    """A blue that darkens downwards, like the active app on the panel."""
    return gradiente("linearGradient", nome, {"x1": 0, "y1": y, "x2": 0, "y2": y + TAM},
                     [(0, cor["royal"], topo), (1, cor["royal"], base)])


def _selecao(cor) -> str:
    return _folha([
        ("normal", dict(margem=4)),
        ("hover", dict(fundo=cor["royal"], opacidade=0.22, margem=4)),
        ("selected", dict(fundo="url(#sel)", margem=4)),
        ("selected+hover", dict(fundo="url(#selh)", margem=4)),
    ], cor, definicoes=[_realce(cor, "sel", 120, 0.55, 0.38),
                        _realce(cor, "selh", 180, 0.65, 0.48)])


def _lista(cor) -> str:
    return _folha([
        ("normal", dict(margem=6)),
        ("hover", dict(fundo=cor["royal"], opacidade=0.22, margem=6)),
        ("pressed", dict(fundo=cor["royal"], opacidade=0.42, margem=6)),
        ("section", dict(margem=6)),
    ], cor)


def _botao(cor) -> str:
    vidro = dict(fundo=cor["silver"], margem=6)
    foco = dict(borda=cor["indicador"], borda_op=0.9, margem=6)
    passa = dict(fundo=cor["royal"], opacidade=0.38, margem=6)
    aperta = dict(fundo=cor["royal"], opacidade=0.6, margem=6)
    return _folha([
        ("normal", dict(**vidro, opacidade=0.09)),
        ("hover", passa), ("focus", foco), ("pressed", aperta),
        ("toolbutton-hover", dict(fundo=cor["royal"], opacidade=0.28, margem=6)),
        ("toolbutton-focus", foco), ("toolbutton-pressed", aperta),
        ("shadow", dict(margem=0)),
        ("mask-normal", dict(fundo=cor["void"])),
    ], cor)


def _campo(cor) -> str:
    borda = dict(borda=cor["indicador"])
    return _folha([
        ("base", dict(fundo=cor["void"], opacidade=0.45, borda=cor["silver"],
                      borda_op=0.14, margem=6)),
        ("hover", dict(**borda, borda_op=0.45, margem=0)),
        ("focus", dict(**borda, borda_op=0.9, margem=0)),
    ], cor, extras=[invisivel("hint-focus-over-base", 210, 0, 2, 2, cor)])


def _abas(cor) -> str:
    """The active tab is a pill. No little line under the name.

    Plasma reuses this drawing on the panel, behind the icon whose popup is open. There it's
    only a light. North stays a pill because it's the one the real tabs use.
    """
    luzes = [(f"{lado}-active-tab", margem) for lado, margem in
             (("south", (8, 6)), ("east", 6), ("west", 6))]
    return _folha(
        [("north-active-tab", dict(fundo=cor["royal"], opacidade=0.4, margem=(8, 6)))]
        + [(nome, dict(fundo=f"url(#luz-{nome})", raio=1, margem=margem))
           for nome, margem in luzes],
        # The whole light fits in the center piece, so a wide frame (the tray) gets an ellipse.
        cor, definicoes=[luz(f"luz-{nome}", 0, 60 * (i + 1), cor, 0.34, raio=TAM / 2 - 1)
                         for i, (nome, _) in enumerate(luzes)])


def _disco(nome, x, y, lado, raio, tom, cor, opacidade=None, traco=None) -> str:
    """A circle in the middle of a fixed-size box."""
    centro = f'cx="{x + lado / 2:g}" cy="{y + lado / 2:g}" r="{raio:g}"'
    op = "" if opacidade is None else f' {"stroke" if traco else "fill"}-opacity="{opacidade}"'
    forma = (f'<circle {centro} fill="none" stroke="{tom}" stroke-width="{traco}"{op}/>'
             if traco else f'<circle {centro} fill="{tom}"{op}/>')
    return peca(nome, [rect(x, y, lado, lado, cor["void"], opacidade=0), forma])


def _regua(cor) -> str:
    pecas = [invisivel("hint-stretch-borders", 200, 0, 1, 1, cor),
             invisivel("hint-handle-size", 180, 0, 18, 18, cor)]
    pecas += quadro("groove", 0, 0, cor, raio=2, fundo=cor["silver"], opacidade=0.16, tam=8)
    pecas += quadro("groove-highlight", 20, 0, cor, raio=2, fundo=cor["indicador"], tam=8)
    for i, eixo in enumerate(("horizontal", "vertical")):
        y = 30 + i * 30
        pecas += [
            _disco(f"{eixo}-slider-shadow", 0, y, 18, 8, cor["void"], cor, 0.35),
            _disco(f"{eixo}-slider-handle", 30, y, 18, 6, cor["silver"], cor),
            _disco(f"{eixo}-slider-hover", 60, y, 18, 7.5, cor["silver"], cor),
            _disco(f"{eixo}-slider-focus", 90, y, 18, 8, cor["indicador"], cor, 0.9, 1.5),
        ]
    return documento(240, 120, pecas)


def _chave(cor) -> str:
    """A 36x20 pill with the knob inside."""
    pecas = [invisivel("hint-stretch-borders", 200, 0, 1, 1, cor),
             invisivel("hint-bar-size", 150, 0, 36, 20, cor)]
    for i, (nome, tom, op) in enumerate((("inactive", cor["silver"], 0.18),
                                         ("active", cor["royal"], 1))):
        y = i * 30
        pinta = f'fill="{tom}" fill-opacity="{op}"'
        pecas += [
            peca(f"{nome}-left", [f'<path d="M 10,{y} A 10 10 0 0 0 10,{y + 20} Z" {pinta}/>']),
            peca(f"{nome}-center", [rect(20, y, 16, 20, tom, opacidade=op)]),
            peca(f"{nome}-right", [f'<path d="M 50,{y} A 10 10 0 0 1 50,{y + 20} Z" {pinta}/>']),
        ]
    pecas += [
        _disco("handle", 0, 70, 20, 7, cor["silver"], cor),
        _disco("handle-hover", 30, 70, 20, 7.5, cor["silver"], cor),
        _disco("handle-pressed", 60, 70, 20, 6.5, cor["silver"], cor),
        _disco("handle-focus", 90, 70, 20, 8.5, cor["celeste"], cor, 0.9, 1.5),
        _disco("handle-shadow", 120, 70, 20, 8, cor["void"], cor, 0.25),
    ]
    return documento(240, 120, pecas)


def _rolagem(cor) -> str:
    pecas = [invisivel("hint-scrollbar-size", 200, 0, 6, 6, cor)]
    for i, (nome, tom, op) in enumerate((
            ("background-horizontal", None, None), ("background-vertical", None, None),
            ("slider", cor["silver"], 0.28), ("mouseover-slider", cor["indicador"], 0.9))):
        pecas += quadro(nome, 0, i * 30, cor, raio=3, fundo=tom, opacidade=op, tam=16)
        pecas += margens(f"{nome}-", 40, i * 30, 3, cor, "inset")
    return documento(240, 120, pecas)


def _medidor(cor) -> str:
    pecas = [invisivel("hint-bar-size", 200, 0, 6, 6, cor)]
    pecas += quadro("bar-inactive", 0, 0, cor, raio=3, fundo=cor["silver"], opacidade=0.16,
                    tam=16)
    pecas += quadro("bar-active", 30, 0, cor, raio=3, fundo=cor["indicador"], tam=16)
    return documento(240, 40, pecas)


def _cabecalho(cor) -> str:
    """No strip, no line: the title breathes on the same glass as the rest."""
    pecas = quadro("header", 0, 0, cor, raio=6) + quadro("footer", 60, 0, cor, raio=6)
    pecas += margens("", 110, 0, 6, cor)
    pecas.append(invisivel("hint-stretch-borders", 230, 0, 1, 1, cor))
    return documento(240, 60, pecas)


def _moldura(cor) -> str:
    return _folha([
        ("plain", dict(fundo=cor["silver"], opacidade=0.05, margem=6)),
        ("raised", dict(fundo=cor["silver"], opacidade=0.07, margem=6)),
        ("sunken", dict(fundo=cor["void"], opacidade=0.3, margem=6)),
    ], cor)


def _linha(cor) -> str:
    """A separator that fades out at the ends."""
    paradas = [(0, cor["silver"], 0), (0.5, cor["silver"], 0.22), (1, cor["silver"], 0)]
    definicoes = [
        gradiente("linearGradient", "deitada", {"x1": 0, "y1": 0, "x2": 200, "y2": 0}, paradas),
        gradiente("linearGradient", "em-pe", {"x1": 0, "y1": 10, "x2": 0, "y2": 210}, paradas)]
    return documento(200, 210, [
        peca("horizontal-line", [rect(0, 0, 200, 1, "url(#deitada)")]),
        peca("vertical-line", [rect(0, 10, 1, 200, "url(#em-pe)")])], definicoes)
