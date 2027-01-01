"""The KDE color scheme (GratiaPlena.colors)."""

from pathlib import Path

from gratia.paleta import rgb

# These numbers come straight from BreezeDark.
EFEITOS = {
    "ColorEffects:Disabled": {
        "Color": "56,56,56",
        "ColorAmount": "0",
        "ColorEffect": "0",
        "ContrastAmount": "0.65",
        "ContrastEffect": "1",
        "IntensityAmount": "0.1",
        "IntensityEffect": "2",
    },
    "ColorEffects:Inactive": {
        "ChangeSelectionColor": "true",
        "Color": "112,111,110",
        "ColorAmount": "0.025",
        "ColorEffect": "2",
        "ContrastAmount": "0.1",
        "ContrastEffect": "2",
        "Enable": "false",
        "IntensityAmount": "0",
        "IntensityEffect": "0",
    },
}

# Group -> (BackgroundNormal, BackgroundAlternate)
FUNDOS = {
    "Button": ("noite", "marinho"),
    "Complementary": ("void", "obsidian"),
    "Header": ("obsidian", "marinho"),
    "Header][Inactive": ("void", "obsidian"),
    "Selection": ("imperial", "imperial"),
    "Tooltip": ("marinho", "noite"),
    "View": ("void", "obsidian"),
    "Window": ("obsidian", "marinho"),
}

TEXTOS = {
    "DecorationFocus": "celeste",
    "DecorationHover": "royal",
    "ForegroundActive": "celeste",
    "ForegroundInactive": "prata_apagada",
    "ForegroundLink": "celeste",
    "ForegroundNegative": "rubi",
    "ForegroundNeutral": "ouro",
    "ForegroundNormal": "silver",
    "ForegroundPositive": "salvia",
    "ForegroundVisited": "visitado",
}

# On top of the selection the text has to be lighter, or it disappears.
TEXTOS_SELECAO = TEXTOS | {
    "ForegroundActive": "sel_link",
    "ForegroundInactive": "silver",
    "ForegroundLink": "sel_link",
    "ForegroundNegative": "sel_rubi",
    "ForegroundNeutral": "sel_ouro",
    "ForegroundPositive": "sel_salvia",
    "ForegroundVisited": "sel_link",
}

BARRA_DE_TITULO = {
    "activeBackground": "obsidian",
    "activeBlend": "silver",
    "activeForeground": "silver",
    "inactiveBackground": "void",
    "inactiveBlend": "prata_apagada",
    "inactiveForeground": "prata_apagada",
}


def gerar(tons: dict, destino: Path) -> Path:
    """Writes GratiaPlena.colors to the destination and returns its path."""

    def cores(nomes: dict) -> dict:
        return {chave: ",".join(map(str, rgb(tons[nome])))
                for chave, nome in nomes.items()}

    secoes = dict(EFEITOS)
    for grupo, (normal, alternado) in FUNDOS.items():
        fundos = {"BackgroundAlternate": alternado, "BackgroundNormal": normal}
        textos = TEXTOS_SELECAO if grupo == "Selection" else TEXTOS
        secoes[f"Colors:{grupo}"] = cores(fundos | textos)
    secoes["General"] = {"ColorScheme": "GratiaPlena", "Name": "Gratia Plena"}
    secoes["KDE"] = {"contrast": "4"}
    secoes["WM"] = cores(BARRA_DE_TITULO)

    blocos = [
        "\n".join([f"[{secao}]", *(f"{c}={v}" for c, v in chaves.items())])
        for secao, chaves in secoes.items()
    ]
    destino.mkdir(parents=True, exist_ok=True)
    arquivo = destino / "GratiaPlena.colors"
    arquivo.write_text("\n\n".join(blocos) + "\n", encoding="utf-8")
    return arquivo
