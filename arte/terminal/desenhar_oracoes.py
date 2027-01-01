#!/usr/bin/env python3
"""Draws the background of the terminal and of the menu: Latin prayers in circles.

Usage: python3 arte/terminal/desenhar_oracoes.py     (needs PySide6 and Cormorant Garamond)

The letters follow a curve instead of a straight line, so they don't get mixed up with the
terminal's text. The background is transparent: Konsole sets the color and opacity. The
menu only shows the bottom right corner, so it gets a crop.
"""

import math
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QGuiApplication, QImage, QPainter, QPen,
                           QPainterPath)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from gratia import paleta  # noqa: E402

DESTINO = paleta.RAIZ / "tema" / "terminal" / "oracoes.png"
LARGURA, ALTURA = 2560, 1440
DO_MENU = paleta.RAIZ / "tema" / "menu_apps" / "oracoes.png"
# The size of Menu.qml plus the bleed. Works at any scale, since Qt enlarges the image.
RECORTE = 720 + 2 * 8, 580 + 2 * 8
# The center of the circles, from the bottom right corner.
CENTRO = QPointF(LARGURA - 300, ALTURA - 250)
FORCA = 0.065  # opacity of the strongest letter

ORACOES = [
    "Ave Maria, gratia plena, Dominus tecum. Benedicta tu in mulieribus, et benedictus fructus "
    "ventris tui, Iesus. Sancta Maria, Mater Dei, ora pro nobis peccatoribus, nunc et in hora "
    "mortis nostrae. Amen",
    "Sub tuum praesidium confugimus, sancta Dei Genetrix; nostras deprecationes ne despicias in "
    "necessitatibus, sed a periculis cunctis libera nos semper, Virgo gloriosa et benedicta. Amen",
    "Gloria Patri, et Filio, et Spiritui Sancto. Sicut erat in principio, et nunc, et semper, et "
    "in saecula saeculorum. Amen",
    "Salve Regina, mater misericordiae, vita, dulcedo et spes nostra, salve. Ad te clamamus, "
    "exsules filii Hevae. Ad te suspiramus, gementes et flentes in hac lacrimarum valle. Eia ergo, "
    "advocata nostra, illos tuos misericordes oculos ad nos converte. O clemens, o pia, o dulcis "
    "Virgo Maria",
    "Pater noster, qui es in caelis, sanctificetur nomen tuum. Adveniat regnum tuum. Fiat voluntas "
    "tua, sicut in caelo et in terra. Panem nostrum quotidianum da nobis hodie, et dimitte nobis "
    "debita nostra, sicut et nos dimittimus debitoribus nostris. Et ne nos inducas in tentationem, "
    "sed libera nos a malo. Amen",
    "Anima Christi, sanctifica me. Corpus Christi, salva me. Sanguis Christi, inebria me. Aqua "
    "lateris Christi, lava me. Passio Christi, conforta me. O bone Iesu, exaudi me. Intra tua "
    "vulnera absconde me",
    "Magnificat anima mea Dominum, et exsultavit spiritus meus in Deo salutari meo, quia respexit "
    "humilitatem ancillae suae. Ecce enim ex hoc beatam me dicent omnes generationes",
    "Angelus Domini nuntiavit Mariae, et concepit de Spiritu Sancto. Ecce ancilla Domini, fiat mihi "
    "secundum verbum tuum. Et Verbum caro factum est, et habitavit in nobis",
    "Ave Maria, gratia plena", "Ad maiorem Dei gloriam", "Ora pro nobis, sancta Dei Genetrix",
    "Totus tuus ego sum, Maria, et omnia mea tua sunt", "Ecce Mater tua",
    "Kyrie eleison, Christe eleison, Kyrie eleison", "Regina caeli, laetare, alleluia",
    "Iesu, mitis et humilis corde, fac cor nostrum secundum cor tuum",
]


def estrela(raio):
    c = raio * 0.13
    caminho = QPainterPath(QPointF(0, -raio))
    for controle, ponta in (((c, -c), (raio, 0)), ((c, c), (0, raio)),
                            ((-c, c), (-raio, 0)), ((-c, -c), (0, -raio))):
        caminho.quadTo(*controle, *ponta)
    return caminho


def encaixar(raio, fonte, evitar):
    """Picks the prayer that goes around the circle with the most natural letter spacing.

    Returns (text, repetitions, slack per letter), skipping the ones in evitar.
    """
    medida = QFontMetricsF(fonte)
    volta = 2 * math.pi * raio
    melhores = []
    for texto in ORACOES:
        trecho = sum(medida.horizontalAdvance(c) for c in texto) + fonte.pixelSize() * 1.4
        for vezes in {max(1, int(volta // trecho)), max(1, round(volta / trecho))}:
            folga = (volta - vezes * trecho) / (vezes * (len(texto) + 1))
            # Prefers long prayers over a short one repeated a thousand times.
            melhores.append((abs(folga - 0.5) + 0.35 * vezes + (100 if texto in evitar else 0),
                             texto, vezes, folga))
    return min(melhores)[1:]


def escrever(p, raio, fonte, cor, comeco, evitar):
    texto, vezes, folga = encaixar(raio, fonte, evitar)
    medida = QFontMetricsF(fonte)
    p.setFont(fonte)
    andado = comeco * raio
    for _ in range(vezes):
        for letra in texto + "\0":
            largura = (fonte.pixelSize() * 1.4 if letra == "\0"
                       else medida.horizontalAdvance(letra))
            p.save()
            p.translate(CENTRO)
            p.rotate(math.degrees((andado + largura / 2) / raio))
            p.translate(0, -raio)
            if letra == "\0":
                p.setPen(Qt.NoPen)
                p.setBrush(cor)
                p.translate(0, -fonte.pixelSize() * 0.3)
                p.drawPath(estrela(fonte.pixelSize() * 0.32))
            else:
                p.setPen(cor)
                p.drawText(QPointF(-largura / 2, 0), letra)
            p.restore()
            andado += largura + folga
    return texto


def main():
    app = QGuiApplication(sys.argv)  # noqa: F841  (as fontes precisam dele)
    tom = QColor("#" + paleta.carregar()["celeste"])
    imagem = QImage(LARGURA, ALTURA, QImage.Format_ARGB32_Premultiplied)
    imagem.fill(Qt.transparent)
    p = QPainter(imagem)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)

    # In the center, Mary's crown of twelve stars.
    coroa = QColor(tom)
    coroa.setAlphaF(FORCA)
    p.setPen(Qt.NoPen)
    p.setBrush(coroa)
    for n in range(12):
        p.save()
        p.translate(CENTRO)
        p.rotate(n * 30)
        p.translate(0, -84)
        p.drawPath(estrela(11))
        p.restore()

    raio, i, usadas = 150.0, 0, []
    limite = math.hypot(CENTRO.x(), CENTRO.y()) + 60
    while raio < limite:
        # The bands alternate size and strength, so the page can breathe.
        tamanho = (30, 22, 26, 20)[i % 4]
        cor = QColor(tom)
        cor.setAlphaF(FORCA * (1, 0.55, 0.8, 0.5)[i % 4])
        fonte = QFont("Cormorant Garamond")
        fonte.setPixelSize(tamanho)
        fonte.setWeight(QFont.Medium)
        fonte.setItalic(bool(i % 2))
        usadas.append(escrever(p, raio, fonte, cor, i * 0.9 - 2.2, usadas[-6:]))
        if i % 4 == 3:
            # A thin line closes each group, like the ones on the ring.
            cor.setAlphaF(FORCA * 0.45)
            p.setPen(QPen(cor, 1))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(CENTRO, raio + 22, raio + 22)
            raio += 14
        raio += tamanho * 1.15 + 26
        i += 1
    p.end()
    imagem.save(str(DESTINO))
    largura, altura = RECORTE
    imagem.copy(LARGURA - largura, ALTURA - altura, largura, altura).save(str(DO_MENU))
    for arquivo in (DESTINO, DO_MENU):
        print(arquivo, arquivo.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
