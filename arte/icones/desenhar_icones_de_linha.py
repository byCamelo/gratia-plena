#!/usr/bin/env python3
"""Draws the system's line icons and saves them to tema/icones_de_linha/.

Usage: python3 arte/icones/desenhar_icones_de_linha.py     (needs PySide6 and fontTools)

Every drawing sits on a 24x24 grid and is made of layers:
  s  round stroke             g  dim stroke (what's missing: signal, charge)
  f  soft fill                p  solid fill
  F  soft + stroke, the body of the icon
In the end strokes become filled outlines, because GTK apps paint the inside of any shape
and would ruin a real stroke.
"""

import json
from pathlib import Path

from fontTools.pens.basePen import BasePen
from fontTools.svgLib.path import parse_path
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainterPath, QPainterPathStroker

DESTINO = Path(__file__).resolve().parent.parent.parent / "tema" / "icones_de_linha"
TRACO = 1.5
OPACIDADES = {"f": 0.2, "g": 0.32}


def caixa(x, y, w, h, r):
    return (f"M{x + r} {y}h{w - 2 * r}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r}a{r} {r} 0 0 1 {-r} {r}"
            f"h{-(w - 2 * r)}a{r} {r} 0 0 1 {-r} {-r}v{-(h - 2 * r)}a{r} {r} 0 0 1 {r} {-r}z")


def bola(x, y, r):
    return f"M{x - r} {y}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0z"


ALTO_FALANTE = ("F", "M4 9.4h2.8l4.4-3.6a.8.8 0 0 1 1.3.6v11.2a.8.8 0 0 1-1.3.6L6.8 14.6H4a1 1 0 0 1"
                "-1-1v-3.2a1 1 0 0 1 1-1z")
ONDAS = ["M15.6 9.6a3.6 3.6 0 0 1 0 4.8", "M18.2 7a7.2 7.2 0 0 1 0 10"]
MIC = [("F", "M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z"),
       ("s", "M6 11a6 6 0 0 0 12 0M12 17v3.5M9 20.5h6")]
SINAL = ["M9 14.9a4.4 4.4 0 0 1 6 0", "M6.2 11.9a8.5 8.5 0 0 1 11.6 0",
         "M3.4 8.9a12.6 12.6 0 0 1 17.2 0"]
RISCO = ("s", "M4.5 4.5l15 15")
SINO = [("F", "M12 3.5a5.5 5.5 0 0 0-5.5 5.5c0 4.6-1.6 5.6-2 7-.1.4.2.7.6.7h13.8c.4 0 .7-.3.6-.7"
         "-.4-1.4-2-2.4-2-7A5.5 5.5 0 0 0 12 3.5z"), ("s", "M10 19.6a2.2 2.2 0 0 0 4 0")]
PILHA = caixa(3, 8, 15.5, 8, 2.2)
RAIO = "M11.7 5.6L7.9 12.5h2.9l-1 5.9 4.4-7.4h-3z"
MONITOR = caixa(3.5, 4.8, 17, 11.4, 2)
JANELA = caixa(3.5, 4.8, 17, 14.4, 2.4)
PASTA = ("M3.5 7.2A1.7 1.7 0 0 1 5.2 5.5h3.6a1.5 1.5 0 0 1 1.1.5l1.6 1.8h7.3a1.7 1.7 0 0 1 1.7 1.7"
         "v7.8a1.7 1.7 0 0 1-1.7 1.7H5.2a1.7 1.7 0 0 1-1.7-1.7z")
FOLHA = ("M7.5 3.5h5.8a1.5 1.5 0 0 1 1 .4l3.2 3.2a1.5 1.5 0 0 1 .5 1.1v10.6a1.7 1.7 0 0 1-1.7 1.7"
         "H7.7A1.7 1.7 0 0 1 6 18.8V5a1.5 1.5 0 0 1 1.5-1.5z")
RODA = bola(12, 12, 8.3)
CADEADO = [("F", caixa(5, 10.5, 14, 9.7, 2.2)), ("s", "M8 10.5V8a4 4 0 0 1 8 0v2.5")]
NUVEM = "M7.4 18.4a4 4 0 0 1-.5-7.9 5.5 5.5 0 0 1 10.6 1.3 3.35 3.35 0 0 1-.6 6.6z"
MAIS = "M12 6v12M6 12h12"


def som(nivel):
    if nivel == 0:
        return [ALTO_FALANTE, ("s", "M16 9.8l4.4 4.4M20.4 9.8L16 14.2")]
    return [ALTO_FALANTE, *(("s" if i < nivel else "g", d) for i, d in enumerate(ONDAS))]


def rede(nivel):
    return [("p", bola(12, 18.2, 1.25)),
            *(("s" if i < nivel else "g", d) for i, d in enumerate(SINAL))]


def pilha(carga, carregando=False):
    pecas = [("s", PILHA), ("s", "M21.2 10.9v2.2")]
    if carga:
        pecas.append(("f" if carregando else "p", caixa(5, 10, max(1.6, 11.5 * carga), 4, 0.8)))
    return pecas + ([("p", RAIO)] if carregando else [])


DESENHOS = {
    **{f"som{i}": som(i) for i in range(3)},
    "som3": [*som(2)],
    "mic": MIC, "mic-mudo": [*MIC, RISCO],
    **{f"rede{i}": rede(i) for i in range(4)},
    "rede-fora": [*rede(0), RISCO],
    "cabo": [("F", caixa(6.5, 4, 11, 9.5, 2)), ("s", "M9.8 7.2v2.4M12 7.2v2.4M14.2 7.2v2.4"),
             ("s", "M12 13.5v4.2M5.5 19.5h4.2M14.3 19.5h4.2"), ("F", bola(12, 19.5, 1.8))],
    "aviao": [("F", "M12 3.2c.9 0 1.5 1 1.5 2.1v4.2l6.8 4.1v1.9l-6.8-2.1v4.1l2 1.6v1.4L12 19.7l-3.5.8"
               "v-1.4l2-1.6v-4.1l-6.8 2.1v-1.9l6.8-4.1V5.3c0-1.1.6-2.1 1.5-2.1z")],
    "escudo": [("F", "M12 3.5l6.4 2.3a.9.9 0 0 1 .6.8v4.7c0 4.3-2.9 7.6-7 9.2-4.1-1.6-7-4.9-7-9.2V6.6"
                "a.9.9 0 0 1 .6-.8z"), ("s", "M9.2 12l2 2 3.7-4")],
    "dente": [("s", "M7 8.2l10 7.7-5 4.3V3.8l5 4.3-10 7.7")],
    "dente-fora": [("g", "M7 8.2l10 7.7-5 4.3V3.8l5 4.3-10 7.7"), RISCO],
    "dente-ligado": [("s", "M7 8.2l10 7.7-5 4.3V3.8l5 4.3-10 7.7"), ("p", bola(4.4, 12, 1.2)),
                     ("p", bola(19.6, 12, 1.2))],
    **{f"pilha{i}": pilha(i / 10) for i in range(11)},
    **{f"pilha{i}c": pilha(i / 10, True) for i in range(11)},
    "sino": SINO, "sino-mudo": [*SINO, RISCO], "sino-novo": [*SINO, ("p", bola(18, 5.4, 2.6))],
    "prancheta": [("F", "M8.5 5H7a1.7 1.7 0 0 0-1.7 1.7v12.1A1.7 1.7 0 0 0 7 20.5h10a1.7 1.7 0 0 0 1.7"
                   "-1.7V6.7A1.7 1.7 0 0 0 17 5h-1.5"), ("s", caixa(8.5, 3.3, 7, 3.6, 1.2)),
                  ("s", "M9 12h6M9 15.7h3.8")],
    "sol": [("F", bola(12, 12, 4)), ("s", "M12 3v1.8M12 19.2V21M3 12h1.8M19.2 12H21M5.6 5.6l1.3 1.3"
            "M17.1 17.1l1.3 1.3M18.4 5.6l-1.3 1.3M6.9 17.1l-1.3 1.3")],
    "lua": [("F", "M19.6 14.2a.5.5 0 0 0-.7-.5A7 7 0 0 1 10.3 5.1a.5.5 0 0 0-.5-.7 8.1 8.1 0 1 0 9.8 9.8"
             "z")],
    "desligar": [("s", "M12 3.6v8.2M7.4 6.5a7.6 7.6 0 1 0 9.2 0")],
    "girar": [("s", "M19.6 12a7.6 7.6 0 1 1-2.4-5.5l2.4 2.3M19.6 4.2v4.6H15")],
    "sair": [("F", "M10.5 20H6.7A1.7 1.7 0 0 1 5 18.3V5.7A1.7 1.7 0 0 1 6.7 4h3.8"),
             ("s", "M15 8l4 4-4 4M19 12H10")],
    "cadeado": CADEADO,
    "pessoa": [("F", bola(12, 8.3, 3.8)), ("F", "M4.9 19.6c.7-3.7 3.5-5.7 7.1-5.7s6.4 2 7.1 5.7")],
    "pessoas": [("F", bola(9, 8.6, 3.4)), ("F", "M2.8 19c.6-3.4 3-5.2 6.2-5.2s5.6 1.8 6.2 5.2"),
                ("s", "M15.6 5.6a3.2 3.2 0 0 1 0 6M17.6 14.4c1.9.7 3.2 2.2 3.6 4.6")],
    "lupa": [("F", bola(10.6, 10.6, 6.1)), ("s", "M15.1 15.1l4.9 4.9")],
    "ajustes": [("s", "M4 7.5h7.6M16.6 7.5H20M4 16.5h3.4M12.4 16.5H20"), ("F", bola(14.1, 7.5, 2.4)),
                ("F", bola(9.9, 16.5, 2.4))],
    "alfinete": [("F", "M9.2 3.8h5.6a.8.8 0 0 1 .8.9l-.7 4.6 2.5 2.6a1.5 1.5 0 0 1-1.1 2.6H7.7a1.5 1.5 0 0"
                  " 1-1.1-2.6l2.5-2.6-.7-4.6a.8.8 0 0 1 .8-.9z"), ("s", "M12 14.5v6")],
    "menu": [("s", "M5 7.5h14M5 12h14M5 16.5h9")],
    "fechar": [("s", "M6.8 6.8l10.4 10.4M17.2 6.8L6.8 17.2")],
    "cima": [("s", "M6 14.8l6-6 6 6")], "baixo": [("s", "M6 9.2l6 6 6-6")],
    "volta": [("s", "M14.8 6l-6 6 6 6")], "vai": [("s", "M9.2 6l6 6-6 6")],
    "sobe": [("s", "M12 19.5v-15M6 10.5l6-6 6 6")],
    "mais": [("s", MAIS)], "menos": [("s", "M6 12h12")], "certo": [("s", "M5.4 12.6l4.3 4.3 8.9-9.4")],
    "copiar": [("F", caixa(8.2, 8.2, 12, 12, 2.2)),
               ("s", "M15.8 8.2V6a2.2 2.2 0 0 0-2.2-2.2H6A2.2 2.2 0 0 0 3.8 6v7.6A2.2 2.2 0 0 0 6 15.8h2.2")],
    "tesoura": [("F", bola(6.8, 17.2, 2.6)), ("F", bola(17.2, 17.2, 2.6)),
                ("s", "M8.2 15l7.6-11M15.8 15L8.2 4")],
    "lixeira": [("F", "M6.4 7.2l.8 11.5a1.8 1.8 0 0 0 1.8 1.7h6a1.8 1.8 0 0 0 1.8-1.7l.8-11.5"),
                ("s", "M4.6 7.2h14.8M9.3 7.2V5.4a1.4 1.4 0 0 1 1.4-1.4h2.6a1.4 1.4 0 0 1 1.4 1.4v1.8"
                 "M10.2 11.2v5M13.8 11.2v5")],
    "lapis": [("F", "M4.8 19.2l.8-3.9L15.5 5.4a1.7 1.7 0 0 1 2.4 0l.7.7a1.7 1.7 0 0 1 0 2.4L8.7 18.4z"),
              ("s", "M13.7 7.2l3.1 3.1")],
    "casa": [("F", "M4.4 11.6a1.7 1.7 0 0 1 .6-1.3l5.9-5a1.7 1.7 0 0 1 2.2 0l5.9 5a1.7 1.7 0 0 1 .6 1.3"
              "v6.7a1.7 1.7 0 0 1-1.7 1.7H6.1a1.7 1.7 0 0 1-1.7-1.7z"), ("s", "M9.7 20v-4.6h4.6V20")],
    "monitor": [("F", MONITOR), ("s", "M9 19.6h6M12 16.2v3.4")],
    "pasta": [("F", PASTA)],
    "pasta-nova": [("F", PASTA), ("s", "M12 10.8v5M9.5 13.3h5")],
    "folha": [("F", FOLHA), ("s", "M9.2 12h5.6M9.2 15.6h3.6")],
    "folha-nova": [("F", FOLHA), ("s", "M12 11v5.4M9.3 13.7h5.4")],
    "baixar": [("s", "M12 4v10.4M7.6 10.4l4.4 4.4 4.4-4.4"),
               ("s", "M4.5 15.8v2.4A1.8 1.8 0 0 0 6.3 20h11.4a1.8 1.8 0 0 0 1.8-1.8v-2.4")],
    "salvar": [("F", "M6 4h9.6a1.7 1.7 0 0 1 1.2.5l2.7 2.7a1.7 1.7 0 0 1 .5 1.2V18a2 2 0 0 1-2 2H6a2 2 0 0 1"
                "-2-2V6a2 2 0 0 1 2-2z"), ("s", "M8 4v4.2h6.6V4M7.8 20v-5.4h8.4V20")],
    "nota": [("s", "M9 17.4V6.6a1 1 0 0 1 .8-1l7.7-1.7a.9.9 0 0 1 1 .9v10.6"), ("F", bola(6.6, 17.4, 2.4)),
             ("F", bola(16.1, 15.4, 2.4))],
    "imagem": [("F", caixa(3.5, 4.8, 17, 14.4, 2.4)), ("s", bola(8.6, 9.6, 1.6)),
               ("s", "M4 17.2l4.6-4.3 3.5 3 3-2.5 5 4.2")],
    "filme": [("F", caixa(3.5, 4.8, 17, 14.4, 2.4)), ("p", "M10.2 9v6l5-3z")],
    "globo": [("F", RODA), ("s", "M3.9 12h16.2M12 3.7c4.6 4.5 4.6 12.1 0 16.6-4.6-4.5-4.6-12.1 0-16.6z")],
    "relogio": [("F", RODA), ("s", "M12 7.3V12l3.1 2")],
    "disco": [("F", caixa(3.5, 6.8, 17, 10.4, 2.4)), ("p", bola(16.8, 12, 1.1)), ("s", "M6.8 12h5.4")],
    "estrela": [("F", "M12 3.6c.8 5 3.4 7.6 8.4 8.4-5 .8-7.6 3.4-8.4 8.4-.8-5-3.4-7.6-8.4-8.4 5-.8 7.6-3.4 "
                 "8.4-8.4z")],
    "grade": [("F", caixa(x, y, 6.6, 6.6, 1.8)) for x in (4.2, 13.2) for y in (4.2, 13.2)],
    "lista": [("s", "M9.5 7H20M9.5 12H20M9.5 17H20"), *(("p", bola(5.2, y, 1.2)) for y in (7, 12, 17))],
    "dividir": [("F", caixa(3.5, 4.8, 17, 14.4, 2.4)), ("s", "M12 4.8v14.4")],
    "aba-nova": [("F", caixa(3.5, 4.8, 17, 14.4, 2.4)), ("s", "M12 9v6M9 12h6")],
    "codigo": [("s", "M8 7.6L3.6 12 8 16.4M16 7.6l4.4 4.4-4.4 4.4M13.6 5l-3.2 14")],
    "jogo": [("F", "M8 7.4h8a5 5 0 0 1 4.9 4.1l.6 3.4a2.5 2.5 0 0 1-4.3 2.1l-1.6-1.8H8.4l-1.6 1.8a2.5 2.5 0"
              " 0 1-4.3-2.1l.6-3.4A5 5 0 0 1 8 7.4z"), ("s", "M8.5 9.9v3M7 11.4h3"),
             ("p", bola(15.2, 10.4, 0.95)), ("p", bola(17, 12.4, 0.95))],
    "paleta": [("F", "M12 3.8a8.2 8.2 0 1 0 0 16.4c1.7 0 2.2-1 1.7-2.3-.5-1.4.2-2.7 1.8-2.7h1.7a3 3 0 0 0 3-"
                "3.2c0-4.6-3.7-8.2-8.2-8.2z"), ("p", bola(8, 10.6, 1.1)), ("p", bola(11.6, 7.8, 1.1)),
               ("p", bola(15.6, 9.4, 1.1))],
    "chip": [("F", caixa(6.5, 6.5, 11, 11, 2.4)), ("s", caixa(10, 10, 4, 4, 0.8)),
             ("s", "M9.5 3.6v2.9M14.5 3.6v2.9M9.5 17.5v2.9M14.5 17.5v2.9M3.6 9.5h2.9M3.6 14.5h2.9"
              "M17.5 9.5h2.9M17.5 14.5h2.9")],
    "maleta": [("F", caixa(3.5, 8, 17, 11.4, 2.2)), ("s", "M9 8V6.4A1.6 1.6 0 0 1 10.6 4.8h2.8A1.6 1.6 0 0 1"
               " 15 6.4V8M3.5 13h17M12 11.8v2.4")],
    "frasco": [("F", "M10.2 4v5l-4.9 8.4A1.7 1.7 0 0 0 6.8 20h10.4a1.7 1.7 0 0 0 1.5-2.6L13.8 9V4"),
               ("s", "M9 4h6M7.9 14.4h8.2")],
    "capelo": [("F", "M12 5.4l9 4.2-9 4.2-9-4.2z"), ("s", "M6.8 11.6v4.2c3 2.2 7.4 2.2 10.4 0v-4.2M21 9.6v5")],
    "ajuda": [("F", RODA), ("s", "M9.7 9.7a2.4 2.4 0 1 1 3.5 2.2c-.8.4-1.2.9-1.2 1.7"),
              ("p", bola(12, 16.3, 1))],
    "info": [("F", RODA), ("s", "M12 11.2v4.9"), ("p", bola(12, 8, 1.05))],
    "alerta": [("F", "M10.4 5.2a1.8 1.8 0 0 1 3.2 0l6.6 11.9a1.8 1.8 0 0 1-1.6 2.7H5.4a1.8 1.8 0 0 1-1.6-2.7z"),
               ("s", "M12 9.8v4"), ("p", bola(12, 16.6, 1))],
    "bussola": [("F", RODA), ("s", "M15.7 8.3l-2.2 5.2-5.2 2.2 2.2-5.2z")],
    "celular": [("F", caixa(6.8, 3.2, 10.4, 17.6, 2.4)), ("s", "M10.8 17.8h2.4")],
    "cofre": [("F", caixa(4, 4.4, 16, 14.6, 2.4)), ("s", bola(12, 11.7, 3.2)),
              ("s", "M12 8.5v1.4M7 19v1.4M17 19v1.4M15.2 11.7h1.6")],
    "impressora": [("s", "M7.2 8.4V4.8A1 1 0 0 1 8.2 3.8h7.6a1 1 0 0 1 1 1v3.6"),
                   ("F", "M7.2 17H5.4a1.8 1.8 0 0 1-1.8-1.8v-5a1.8 1.8 0 0 1 1.8-1.8h13.2a1.8 1.8 0 0 1 1.8 1.8"
                    "v5a1.8 1.8 0 0 1-1.8 1.8h-1.8"), ("s", caixa(7.2, 13.6, 9.6, 6.6, 1))],
    "nuvem": [("F", NUVEM)],
    "camera": [("F", "M5.4 7.2h2.2l1.2-1.8a1.2 1.2 0 0 1 1-.6h4.4a1.2 1.2 0 0 1 1 .6l1.2 1.8h2.2a1.9 1.9 0 0 1 "
                "1.9 1.9v8a1.9 1.9 0 0 1-1.9 1.9H5.4a1.9 1.9 0 0 1-1.9-1.9v-8a1.9 1.9 0 0 1 1.9-1.9z"),
               ("s", bola(12, 12.8, 3.4))],
    "teclado": [("F", caixa(2.8, 6.6, 18.4, 10.8, 2.4)), ("s", "M8.4 14.2h7.2"),
                *(("p", bola(x, 10.3, 0.95)) for x in (6.8, 10.3, 13.7, 17.2))],
    "tocar": [("p", "M8.4 6.4a1 1 0 0 1 1.5-.9l8.6 5.6a1 1 0 0 1 0 1.8l-8.6 5.6a1 1 0 0 1-1.5-.9z")],
    "pausar": [("p", caixa(6.8, 5.6, 3.8, 12.8, 1.3)), ("p", caixa(13.4, 5.6, 3.8, 12.8, 1.3))],
    "parar": [("p", caixa(6.6, 6.6, 10.8, 10.8, 2.2))],
    "pular": [("p", "M5.6 6.8a1 1 0 0 1 1.5-.8l8 5.2a1 1 0 0 1 0 1.6l-8 5.2a1 1 0 0 1-1.5-.8z"),
              ("s", "M18.2 6.6v10.8")],
    "recuar": [("p", "M18.4 6.8a1 1 0 0 0-1.5-.8l-8 5.2a1 1 0 0 0 0 1.6l8 5.2a1 1 0 0 0 1.5-.8z"),
               ("s", "M5.8 6.6v10.8")],
    "embaralhar": [("s", "M3.6 16.8h2.6a3.6 3.6 0 0 0 2.8-1.3l6-6.8a3.6 3.6 0 0 1 2.8-1.3h2.6M3.6 7.4h2.6"
                    "A3.6 3.6 0 0 1 9 8.7l.9 1M14.1 14.5l.9 1a3.6 3.6 0 0 0 2.8 1.3h2.6"
                    "M17.9 4.9l2.5 2.5-2.5 2.5M17.9 14.3l2.5 2.5-2.5 2.5")],
    "repetir": [("s", "M4.4 11.4V10A3 3 0 0 1 7.4 7h12M16.8 4.4L19.4 7l-2.6 2.6M19.6 12.6V14a3 3 0 0 1-3 "
                 "3h-12M7.2 14.4L4.6 17l2.6 2.6")],
    "repetir-uma": [("s", "M4.4 11.4V10A3 3 0 0 1 7.4 7h12M16.8 4.4L19.4 7l-2.6 2.6M19.6 12.6V14a3 3 0 0 1"
                     "-3 3h-12M7.2 14.4L4.6 17l2.6 2.6M11.2 10.9l1.2-.8v3.9")],
    "atualizar": [("F", RODA), ("s", "M12 16V8.4M8.8 11.4L12 8.2l3.2 3.2")],
    # ---- the ones System Settings asks for
    "tecla": [("F", caixa(4, 4, 16, 16, 3.2)), ("s", "M9.2 14.8l5.6-5.6M10.4 9.2h4.4v4.4")],
    "rato": [("F", caixa(7, 3.2, 10, 17.6, 5)), ("s", "M12 6.8v3.2")],
    "touchpad": [("F", caixa(3.5, 5, 17, 14, 2.6)), ("s", "M3.5 15h17M12 15v4")],
    "toque": [("F", MONITOR), ("p", bola(12, 10.5, 1.4)), ("s", bola(12, 10.5, 3.5)), ("s", "M9 19.6h6")],
    "caneta": [("F", "M13.2 6.4H6.3a2.2 2.2 0 0 0-2.2 2.2v8.9a2.2 2.2 0 0 0 2.2 2.2h8.9a2.2 2.2 0 0 0 2.2-2.2v-6.9"),
               ("s", "M9.6 14.2l.8-2.9 7.7-7.7 2.1 2.1-7.7 7.7z")],
    "acesso": [("F", RODA), ("p", bola(12, 7.6, 1.15)),
               ("s", "M7.9 10.3l4.1 1 4.1-1M12 11.3v2.9l-2 3.4M12 14.2l2 3.4")],
    "raio": [("F", "M13 3.6L6.2 13.1h5l-1 7.3 7.6-10.1h-5.2z")],
    "nuvem-conta": [("F", NUVEM), ("p", bola(12, 11.5, 1.4)), ("s", "M9.4 15.9c.4-1.4 1.4-2 2.6-2s2.2.6 2.6 2")],
    "tomada": [("F", "M6.6 8.2h10.8v3.3a5.4 5.4 0 0 1-10.8 0z"), ("s", "M9 4v4.2M15 4v4.2M12 16.9v3.6")],
    "ponte": [("F", bola(5.4, 12, 2.1)), ("F", bola(18.6, 12, 2.1)), ("F", caixa(9.7, 9, 4.6, 6, 1.3)),
              ("s", "M7.5 12h2.2M14.3 12h2.2")],
    "remoto": [("F", MONITOR), ("s", "M9 19.6h6M12 16.2v3.4M8.6 10.5h6.6M12.8 8.1l2.4 2.4-2.4 2.4")],
    "pincel": [("F", "M20 4c-3.8.9-8.3 4.7-10.3 8.2l2.1 2.1C15.3 12.3 19.1 7.8 20 4z"),
               ("F", "M8.3 13.4c-1.9.1-3 1.3-3.2 3-.1 1.3-.7 2-1.6 2.6 2.8 1 6.7.4 7.1-3z")],
    "cores": [("F", bola(12, 8.6, 4.5)), ("F", bola(8.5, 14.7, 4.5)), ("F", bola(15.5, 14.7, 4.5))],
    "janela": [("F", JANELA), ("s", "M3.5 9.2h17"), ("s", caixa(7, 12.2, 6, 3.6, 1.2))],
    "moldura": [("F", JANELA), ("s", "M3.5 9.2h17"), *(("p", bola(x, 7, 0.7)) for x in (13.6, 15.8, 18))],
    "janelas": [("F", caixa(3.5, 8.4, 11.6, 10.6, 2)),
                ("s", "M7.6 8.4V6.7a1.9 1.9 0 0 1 1.9-1.9h9.1a1.9 1.9 0 0 1 1.9 1.9v7.1"
                 "a1.9 1.9 0 0 1-1.9 1.9h-3.5M3.5 12h11.6")],
    "janela-certo": [("F", JANELA), ("s", "M3.5 9.2h17M9 14.2l2 2 4-4.1")],
    "janela-x": [("F", JANELA), ("s", "M3.5 9.2h17M10 12l4 4.4M14 12l-4 4.4")],
    "alternar": [("F", caixa(7.3, 5, 9.4, 14, 2.2)), ("s", "M4 8v8M20 8v8")],
    "areas": [("p", caixa(3.5, 5.4, 7.7, 5.8, 1.5)), *(("F", caixa(x, y, 7.7, 5.8, 1.5))
              for x, y in ((12.8, 5.4), (3.5, 12.8), (12.8, 12.8)))],
    "atividades": [*(("F", bola(x, y, 2.8)) for x, y in ((12, 6.6), (6.4, 16.2), (17.6, 16.2))),
                   ("s", "M10.6 9L7.8 13.7M13.4 9l2.8 4.7M9.2 16.2h5.6")],
    "camadas": [("F", "M12 4l8.5 4.3L12 12.6 3.5 8.3z"),
                ("s", "M3.5 12.2l8.5 4.3 8.5-4.3M3.5 16l8.5 4.3 8.5-4.3")],
    "ponteiro": [("F", "M6.2 4.5c-.2-.6.4-1.1 1-.8l11.2 6.3c.6.3.5 1.2-.1 1.4l-4.8 1.3-2.3 4.4c-.3.6"
                  "-1.2.5-1.4-.1z")],
    "letra": [("s", "M5.4 19L11.3 5h1.4l5.9 14M7.6 14.2h8.8")],
    "letras": [("s", "M3.4 18L8 6.5h1L13.6 18M5 14.2h7"), ("F", bola(17.5, 15.1, 2.7)), ("s", "M20.2 12.2V18")],
    "movimento": [("F", bola(15.6, 12, 4.8)), ("s", "M3.5 8h6M5.5 12h3.2M3.5 16h6")],
    "brilhos": [("F", "M10.3 5c.7 4.3 2.9 6.5 7.2 7.2-4.3.7-6.5 2.9-7.2 7.2-.7-4.3-2.9-6.5-7.2-7.2"
                 " 4.3-.7 6.5-2.9 7.2-7.2z"),
                ("p", "M18.4 3.2c.3 1.7 1.2 2.6 2.9 2.9-1.7.3-2.6 1.2-2.9 2.9-.3-1.7-1.2-2.6-2.9-2.9"
                 " 1.7-.3 2.6-1.2 2.9-2.9z")],
    "abertura": [("F", JANELA), ("p", "M12 7.4c.3 1.9 1.3 2.9 3.2 3.2-1.9.3-2.9 1.3-3.2 3.2-.3-1.9-1.3"
                  "-2.9-3.2-3.2 1.9-.3 2.9-1.3 3.2-3.2z"), ("s", "M8.5 16.4h7")],
    "dia-noite": [("F", RODA), ("p", "M12 3.7a8.3 8.3 0 0 1 0 16.6z")],
    "preferidos": [*(("F", caixa(x, y, 6.6, 6.6, 1.8)) for x, y in ((4.2, 4.2), (4.2, 13.2), (13.2, 13.2))),
                   ("p", "M16.5 3.2c.4 2.7 1.7 4 4.4 4.4-2.7.4-4 1.7-4.4 4.4-.4-2.7-1.7-4-4.4-4.4"
                    " 2.7-.4 4-1.7 4.4-4.4z")],
    "folha-vai": [("F", FOLHA), ("s", "M9.2 14h5.2M12.2 11.8l2.2 2.2-2.2 2.2")],
    "balao": [("F", "M5.3 4.8h13.4a1.8 1.8 0 0 1 1.8 1.8v7.8a1.8 1.8 0 0 1-1.8 1.8h-6.3l-4.1 3.6"
               "v-3.6h-3a1.8 1.8 0 0 1-1.8-1.8V6.6a1.8 1.8 0 0 1 1.8-1.8z"), ("s", "M8 10.5h8")],
    "bandeira": [("F", "M6.2 4.8h11.7l-2.4 3.9 2.4 3.9H6.2"), ("s", "M6.2 3.5v17")],
    "carteira": [("F", caixa(3.5, 6, 17, 12.8, 2.6)), ("s", "M20.5 10.3h-4a2.1 2.1 0 0 0 0 4.2h4")],
    "entrar": [("F", "M13.5 4h3.8A1.7 1.7 0 0 1 19 5.7v12.6a1.7 1.7 0 0 1-1.7 1.7h-3.8"),
               ("s", "M9.5 8l4 4-4 4M13.5 12h-9")],
    "engrenagem": [("F", bola(12, 12, 5.7)), ("s", bola(12, 12, 2)),
                   ("s", "M12 3.4v2.9M12 17.7v2.9M3.4 12h2.9M17.7 12h2.9M5.9 5.9L8 8M16 16l2.1 2.1"
                    "M18.1 5.9L16 8M8 16l-2.1 2.1")],
    "iniciar": [("F", RODA), ("p", "M10.2 8.7a.6.6 0 0 1 .9-.5l5 3.3a.6.6 0 0 1 0 1l-5 3.3a.6.6 0 0 1-.9-.5z")],
    "pulso": [("F", caixa(3.5, 5.4, 17, 13.2, 2.6)), ("s", "M6.5 12.2h2.5l1.7-3.5 2.4 6.2 1.6-2.7h2.8")],
    "ortografia": [("s", "M3.8 14.5L7.5 5h1l3.7 9.5M5.2 11.2h5.6M12.4 17l2.7 2.7 5.5-6.2")],
    "bordas": [("F", JANELA), ("s", "M7.2 11.6V8.4h3.4M16.8 12.4v3.2h-3.4")],
    "cd": [("F", RODA), ("s", bola(12, 12, 2.3))],
    "enviar": [("F", "M20.2 3.9L3.9 9.4a.6.6 0 0 0 0 1.1l6.6 3 3 6.6a.6.6 0 0 0 1.1 0z"),
               ("s", "M10.5 13.5l4-4")],
}


class Caneta(BasePen):
    def __init__(self):
        super().__init__(None)
        self.caminho = QPainterPath()
        self.caminho.setFillRule(Qt.WindingFill)

    def _moveTo(self, p):
        self.caminho.moveTo(*p)

    def _lineTo(self, p):
        self.caminho.lineTo(*p)

    def _curveToOne(self, a, b, c):
        self.caminho.cubicTo(*(QPointF(*p) for p in (a, b, c)))

    def _closePath(self):
        self.caminho.closeSubpath()


def ler(d: str) -> QPainterPath:
    caneta = Caneta()
    parse_path(d, caneta)
    return caneta.caminho


def riscar(caminho: QPainterPath) -> QPainterPath:
    traco = QPainterPathStroker()
    traco.setWidth(TRACO)
    traco.setCapStyle(Qt.RoundCap)
    traco.setJoinStyle(Qt.RoundJoin)
    traco.setCurveThreshold(0.05)
    return traco.createStroke(caminho).simplified()


def escrever(caminho: QPainterPath) -> str:
    def n(v):
        return f"{v:.2f}".rstrip("0").rstrip(".").replace("-0.", "-.") or "0"
    partes, i = [], 0
    while i < caminho.elementCount():
        e = caminho.elementAt(i)
        if e.isCurveTo():
            pontos = [caminho.elementAt(i + k) for k in range(3)]
            partes.append("C" + " ".join(f"{n(p.x)} {n(p.y)}" for p in pontos))
            i += 3
        else:
            partes.append(f"{'M' if e.isMoveTo() else 'L'}{n(e.x)} {n(e.y)}")
            i += 1
    return "".join(partes) + "Z"


def desenhar(camadas) -> str:
    formas = []
    for tipo, d in camadas:
        caminho = ler(d)
        for t in ("f", "s") if tipo == "F" else (tipo,):
            forma = riscar(caminho) if t in "sg" else caminho
            opacidade = f' fill-opacity="{OPACIDADES[t]}"' if t in OPACIDADES else ""
            regra = ' fill-rule="evenodd"' if t in "sg" else ""
            formas.append(f'<path d="{escrever(forma)}"{regra}{opacidade}/>')
    return "\n".join(formas) + "\n"


def main():
    DESTINO.mkdir(parents=True, exist_ok=True)
    (DESTINO / "desenhos.json").write_text(
        json.dumps({n: desenhar(c) for n, c in DESENHOS.items()}, indent=0, ensure_ascii=False)
        + "\n", encoding="utf-8")
    print(f"{len(DESENHOS)} desenhos em {DESTINO}")


if __name__ == "__main__":
    main()
