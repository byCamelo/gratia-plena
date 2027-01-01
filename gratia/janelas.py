"""The window decorations (Aurorae theme): title bar, borders, buttons and shadow.

Made for KWin's Aurorae v2, which also builds everything from nine pieces found by id. The
shadow is part of the pieces: whatever falls in the padding (Padding* in the rc) becomes
shadow, and the rest is the window.

Only the top corners are rounded. Aurorae doesn't clip the window's content, so it would
cover a round corner at the bottom anyway.
"""

from pathlib import Path

from gratia import paleta
from gratia.pecas_svg import canto, documento, gradiente, peca, rect, recuar

NOME = "GratiaPlena"

SOMBRA = 24
RAIO = 6
BOTAO = 16
ALTURA_TITULO = 22
BORDA_TITULO = 6

# (position in the gradient, opacity), from the window outwards
PARADAS_SOMBRA = [(0, 0.45), (0.5, 0.15), (1, 0)]

# The outer pieces combine the shadow with the corner (top) or the border (bottom).
LATERAL = SOMBRA + RAIO
ALTO = SOMBRA + RAIO
MIOLO = 32

# piece prefix -> (x in the file, border color)
QUADROS = {"decoration": (0, "royal"), "decoration-inactive": (100, "noite")}
MAXIMIZADOS = ["decoration-maximized", "decoration-maximized-inactive"]

# state -> (background, stroke, stroke opacity)
ESTADOS = {
    "active": (None, "silver", None),
    "hover": ("noite", "silver", None),
    "pressed": ("imperial", "silver", None),
    "inactive": (None, "prata_apagada", None),
    "hover-inactive": ("noite", "silver", None),
    "pressed-inactive": ("imperial", "silver", None),
    "deactivated": (None, "prata_apagada", 0.4),
    "deactivated-inactive": (None, "prata_apagada", 0.4),
}
# The close button warns you in ruby.
FECHAR = {
    "hover": ("noite", "rubi", None),
    "pressed": ("rubi", "obsidian", None),
    "hover-inactive": ("noite", "rubi", None),
    "pressed-inactive": ("rubi", "obsidian", None),
}

# button -> strokes, in a 16 px square
SIMBOLOS = {
    "minimize": ["M 4.5,10.5 H 11.5"],
    "maximize": ["M 4.5,4.5 H 11.5 V 11.5 H 4.5 Z"],
    "restore": ["M 4.5,6.5 H 9.5 V 11.5 H 4.5 Z",
                "M 6.5,6.5 V 4.5 H 11.5 V 9.5 H 9.5"],
    "close": ["M 4.5,4.5 L 11.5,11.5", "M 11.5,4.5 L 4.5,11.5"],
}

METADATA = """[Desktop Entry]
Name=Gratia Plena
X-KDE-PluginInfo-Name=GratiaPlena
X-KDE-PluginInfo-Version=1.0
"""


def gerar(tons: dict, destino: Path) -> Path:
    """Writes aurorae/themes/GratiaPlena to the destination and returns the folder."""
    tema = destino / "aurorae" / "themes" / NOME
    tema.mkdir(parents=True, exist_ok=True)
    cor = {nome: f"#{valor}" for nome, valor in tons.items()}
    arquivos = {
        "decoration.svg": _decoracao(cor),
        **{f"{botao}.svg": _botao(botao, cor) for botao in SIMBOLOS},
        f"{NOME}rc": _rc(tons),
        "metadata.desktop": METADATA,
    }
    for nome, texto in arquivos.items():
        (tema / nome).write_text(texto, encoding="utf-8")
    return tema


def _decoracao(cor: dict) -> str:
    definicoes = []
    # Without this KSvg repeats the borders instead of stretching them.
    pecas = [rect(200, 50, 1, 1, cor["void"], opacidade=0).replace(
        " ", ' id="hint-stretch-borders" ', 1)]
    for prefixo, (x, borda) in QUADROS.items():
        novas, gradientes = _quadro(prefixo, x, cor[borda], cor)
        pecas += novas
        definicoes += gradientes
    # Maximized: just the bar, no corners, no border, no shadow.
    for i, prefixo in enumerate(MAXIMIZADOS):
        pecas.append(peca(f"{prefixo}-center",
                          [rect(200 + i * 40, 0, MIOLO, MIOLO, cor["obsidian"])]))
    return documento(280, 100, pecas, definicoes)


def _quadro(prefixo: str, ox: int, borda: str, cor: dict):
    """The nine pieces of a frame, drawn starting at (ox, 0)."""
    pecas, definicoes = [], []
    obsidiana = cor["obsidian"]
    paradas = [(pos, cor["void"], opacidade) for pos, opacidade in PARADAS_SOMBRA]

    def linear(nome, x1, y1, x2, y2):
        definicoes.append(gradiente(
            "linearGradient", f"{prefixo}-sombra-{nome}",
            {"x1": x1, "y1": y1, "x2": x2, "y2": y2}, paradas))
        return f"url(#{prefixo}-sombra-{nome})"

    def radial(nome, cx, cy, raio, degraus):
        definicoes.append(gradiente(
            "radialGradient", f"{prefixo}-sombra-{nome}",
            {"cx": cx, "cy": cy, "r": raio}, degraus))
        return f"url(#{prefixo}-sombra-{nome})"

    def nova(pos, *formas):
        pecas.append(peca(f"{prefixo}-{pos}", list(formas)))

    # Where the window starts and ends inside the drawing.
    esquerda, topo = ox + SOMBRA, SOMBRA
    meio_x, meio_y = ox + LATERAL, ALTO
    direita_x = meio_x + MIOLO
    baixo_y = meio_y + MIOLO
    direita = direita_x + LATERAL - SOMBRA
    base = baixo_y + 1

    nova("center", rect(meio_x, meio_y, MIOLO, MIOLO, obsidiana))
    nova("top",
         rect(meio_x, 0, MIOLO, SOMBRA, linear("top", 0, topo, 0, 0)),
         rect(meio_x, topo, MIOLO, 1, borda),
         rect(meio_x, topo + 1, MIOLO, RAIO - 1, obsidiana))
    nova("bottom",
         rect(meio_x, base, MIOLO, SOMBRA,
              linear("bottom", 0, base, 0, base + SOMBRA)),
         rect(meio_x, baixo_y, MIOLO, 1, borda))
    nova("left",
         rect(ox, meio_y, SOMBRA, MIOLO, linear("left", esquerda, 0, ox, 0)),
         rect(esquerda, meio_y, 1, MIOLO, borda),
         rect(esquerda + 1, meio_y, RAIO - 1, MIOLO, obsidiana))
    nova("right",
         rect(direita, meio_y, SOMBRA, MIOLO,
              linear("right", direita, 0, direita + SOMBRA, 0)),
         rect(direita - 1, meio_y, 1, MIOLO, borda),
         rect(direita_x, meio_y, RAIO - 1, MIOLO, obsidiana))

    # At the top the shadow follows the arc, centered on the corner's center.
    degraus = [(round((RAIO + SOMBRA * pos) / (RAIO + SOMBRA), 3), tom, opacidade)
               for pos, tom, opacidade in paradas]
    for pos, x, jx, cx in (("topleft", ox, esquerda, meio_x),
                           ("topright", direita_x, direita_x, direita_x)):
        caixa = (jx, topo, RAIO, RAIO)
        nova(pos,
             rect(x, 0, LATERAL, ALTO,
                  radial(pos, cx, ALTO, SOMBRA + RAIO, degraus)),
             canto(pos, *caixa, RAIO, borda),
             canto(pos, *recuar(pos, *caixa), RAIO - 1, obsidiana))

    # At the bottom the corner is square, so the shadow goes around it.
    for pos, x, jx, fora, quina, lado in (
            ("bottomleft", ox, esquerda, ox, esquerda, "left"),
            ("bottomright", direita_x, direita_x, direita, direita, "right")):
        dx = -SOMBRA if lado == "left" else SOMBRA
        nova(pos,
             rect(fora, baixo_y, SOMBRA, 1,
                  linear(f"{pos}-lado", quina, 0, quina + dx, 0)),
             rect(jx, base, RAIO, SOMBRA,
                  linear(f"{pos}-baixo", 0, base, 0, base + SOMBRA)),
             rect(fora, base, SOMBRA, SOMBRA,
                  radial(pos, quina, base, SOMBRA, paradas)),
             rect(jx, baixo_y, RAIO, 1, borda))
    return pecas, definicoes


def _botao(botao: str, cor: dict) -> str:
    """One 16 px "-center" frame per state."""
    pecas = []
    for i, (estado, visual) in enumerate(ESTADOS.items()):
        if botao == "close":
            visual = FECHAR.get(estado, visual)
        fundo, traco, opacidade = visual
        x = i * (BOTAO + 4)
        # Aurorae stretches the piece's box to the button's size, so it needs all 16 px.
        formas = [rect(x, 0, BOTAO, BOTAO, cor["void"], opacidade=0)]
        if fundo:
            meio = BOTAO // 2
            formas.append(f'<circle cx="{x + meio}" cy="{meio}" r="{meio}" '
                          f'fill="{cor[fundo]}"/>')
        apagado = "" if opacidade is None else f' stroke-opacity="{opacidade}"'
        formas += [
            f'<path d="{_deslocar(d, x)}" fill="none" stroke="{cor[traco]}" '
            f'stroke-width="1.2" stroke-linecap="round"{apagado}/>'
            for d in SIMBOLOS[botao]]
        pecas.append(peca(f"{estado}-center", formas))
    return documento(len(ESTADOS) * (BOTAO + 4), BOTAO, pecas)


def _deslocar(d: str, x: int) -> str:
    """Adds x to the abscissas of a path that only has M, L, H, V and Z."""
    partes, comando = [], ""
    for parte in d.split():
        if parte.isalpha():
            comando = parte
        elif comando == "H":
            parte = f"{float(parte) + x:g}"
        elif comando in ("M", "L"):
            px, py = parte.split(",")
            parte = f"{float(px) + x:g},{py}"
        partes.append(parte)
    return " ".join(partes)


def _rc(tons: dict) -> str:
    def tripla(nome):
        return ",".join(map(str, paleta.rgb(tons[nome])))

    geral = {
        "ActiveTextColor": tripla("silver"),
        "InactiveTextColor": tripla("prata_apagada"),
        "TitleAlignment": "Center",
        "TitleVerticalAlignment": "Center",
        "UseTextShadow": "false",
        "Shadow": "true",
        # Nothing on the left; minimize, maximize and close on the right.
        "LeftButtons": "",
        "RightButtons": "IAX",
    }
    desenho = {
        "BorderLeft": 1,
        "BorderRight": 1,
        "BorderBottom": 1,
        "TitleHeight": ALTURA_TITULO,
        "TitleEdgeTop": BORDA_TITULO,
        "TitleEdgeBottom": BORDA_TITULO,
        "TitleEdgeLeft": 8,
        "TitleEdgeRight": 8,
        "TitleEdgeTopMaximized": 3,
        "TitleEdgeBottomMaximized": 3,
        "TitleEdgeLeftMaximized": 8,
        "TitleEdgeRightMaximized": 8,
        "TitleBorderLeft": 8,
        "TitleBorderRight": 8,
        "ButtonWidth": BOTAO,
        "ButtonHeight": BOTAO,
        "ButtonSpacing": 14,
        # centers the button vertically in the title bar
        "ButtonMarginTop": (ALTURA_TITULO - BOTAO) // 2,
        "ButtonMarginTopMaximized": (ALTURA_TITULO - BOTAO) // 2,
        "ExplicitButtonSpacer": 10,
        "PaddingLeft": SOMBRA,
        "PaddingRight": SOMBRA,
        "PaddingTop": SOMBRA,
        "PaddingBottom": SOMBRA,
    }
    secoes = {"General": geral, "Layout": desenho}
    return "\n".join(
        f"[{nome}]\n" + "".join(f"{c}={v}\n" for c, v in valores.items())
        for nome, valores in secoes.items())
