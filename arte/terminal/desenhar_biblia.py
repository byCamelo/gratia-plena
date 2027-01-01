#!/usr/bin/env python3
"""Draws the background of the terminal and of the menu: pages of an old Latin Bible.

Usage: python3 arte/terminal/desenhar_biblia.py     (needs PySide6)

Two columns of blackletter per page, illuminated initials, titles in gold and a vine along the
fold. All of it very faint, so it stays behind the terminal's text. The background is
transparent: Konsole sets the color and opacity, and anchors the image to the bottom right
corner. The menu only shows that corner, so it gets a crop, and that's where the Magnificat is.
"""

import math
import random
import re
import sys
from itertools import cycle
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QFontMetricsF, QGuiApplication, QImage,
                           QPainter, QPainterPath, QPen)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from gratia import paleta  # noqa: E402

DESTINO = paleta.RAIZ / "tema" / "terminal" / "oracoes.png"
LARGURA, ALTURA = 2560, 1440
DO_MENU = paleta.RAIZ / "tema" / "menu_apps" / "oracoes.png"
# The size of Menu.qml plus the bleed. Works at any scale, since Qt enlarges the image.
RECORTE = 720 + 2 * 8, 580 + 2 * 8
# The same blackletter as the name on the login screen.
FONTE = paleta.RAIZ / "tema" / "login" / "ManufacturingConsent.ttf"

# How strong each thing is. Raise these and the terminal gets hard to read.
TEXTO, OURO, RAMO = 0.062, 0.12, 0.085

# A page is exactly as wide as the crop: margin, column, gap, column, margin.
PAGINA, MARGEM, VAO = RECORTE[0], 46, 34
COLUNA = (PAGINA - 2 * MARGEM - VAO) / 2
LINHA, CORPO = 34, 25
LINHAS = (ALTURA - 40) // LINHA
CAPITULAR = 4  # lines
COMECO = LINHAS - (RECORTE[1] - 52) // LINHA  # the first line inside the crop

# (title, text). The first letter becomes the illuminated initial.
MAGNIFICAT = ("Canticum Mariae",
    "Magnificat anima mea Dominum: et exsultavit spiritus meus in Deo salutari meo. Quia respexit "
    "humilitatem ancillae suae: ecce enim ex hoc beatam me dicent omnes generationes. Quia fecit "
    "mihi magna qui potens est: et sanctum nomen eius. Et misericordia eius a progenie in "
    "progenies timentibus eum. Fecit potentiam in brachio suo: dispersit superbos mente cordis "
    "sui. Deposuit potentes de sede, et exaltavit humiles. Esurientes implevit bonis: et divites "
    "dimisit inanes. Suscepit Israel puerum suum, recordatus misericordiae suae.")
AVE = ("Salutatio Angelica",
    "Ave Maria, gratia plena, Dominus tecum. Benedicta tu in mulieribus, et benedictus fructus "
    "ventris tui, Iesus. Sancta Maria, Mater Dei, ora pro nobis peccatoribus, nunc et in hora "
    "mortis nostrae. Amen.")
SUB_TUUM = ("Antiphona",
    "Sub tuum praesidium confugimus, sancta Dei Genetrix; nostras deprecationes ne despicias in "
    "necessitatibus, sed a periculis cunctis libera nos semper, Virgo gloriosa et benedicta.")
OUTROS = [
    ("Evangelium secundum Lucam",
     "Missus est angelus Gabriel a Deo in civitatem Galilaeae, cui nomen Nazareth, ad virginem "
     "desponsatam viro, cui nomen erat Ioseph, de domo David: et nomen virginis Maria. Et "
     "ingressus angelus ad eam dixit: Ave gratia plena: Dominus tecum: benedicta tu in "
     "mulieribus. Quae cum audisset, turbata est in sermone eius, et cogitabat qualis esset ista "
     "salutatio. Et ait angelus ei: Ne timeas, Maria: invenisti enim gratiam apud Deum. Dixit "
     "autem Maria: Ecce ancilla Domini: fiat mihi secundum verbum tuum."),
    ("Evangelium secundum Ioannem",
     "In principio erat Verbum, et Verbum erat apud Deum, et Deus erat Verbum. Hoc erat in "
     "principio apud Deum. Omnia per ipsum facta sunt: et sine ipso factum est nihil, quod factum "
     "est. In ipso vita erat, et vita erat lux hominum: et lux in tenebris lucet, et tenebrae eam "
     "non comprehenderunt. Et Verbum caro factum est, et habitavit in nobis."),
    ("Oratio Dominica",
     "Pater noster, qui es in caelis, sanctificetur nomen tuum. Adveniat regnum tuum. Fiat "
     "voluntas tua, sicut in caelo et in terra. Panem nostrum quotidianum da nobis hodie, et "
     "dimitte nobis debita nostra, sicut et nos dimittimus debitoribus nostris. Et ne nos inducas "
     "in tentationem, sed libera nos a malo. Amen."),
    ("Antiphona",
     "Salve Regina, mater misericordiae, vita, dulcedo et spes nostra, salve. Ad te clamamus, "
     "exsules filii Hevae. Ad te suspiramus, gementes et flentes in hac lacrimarum valle. Eia "
     "ergo, advocata nostra, illos tuos misericordes oculos ad nos converte. O clemens, o pia, o "
     "dulcis Virgo Maria."),
    ("Anima Christi",
     "Anima Christi, sanctifica me. Corpus Christi, salva me. Sanguis Christi, inebria me. Aqua "
     "lateris Christi, lava me. Passio Christi, conforta me. O bone Iesu, exaudi me. Intra tua "
     "vulnera absconde me."),
    ("Doxologia",
     "Gloria Patri, et Filio, et Spiritui Sancto. Sicut erat in principio, et nunc, et semper, et "
     "in saecula saeculorum. Amen."),
]


class Pagina:
    """Draws on the image. Lines are counted from the top; the last one is at the bottom."""

    def __init__(self, p, familia, tons):
        self.p, self.familia = p, familia
        self.azul, self.ouro = QColor("#" + tons["celeste"]), QColor("#" + tons["ouro"])
        self.corpo = self.letra(CORPO)
        self.medida = QFontMetricsF(self.corpo)
        self.sorte = random.Random(33)

    def letra(self, tamanho):
        fonte = QFont(self.familia)
        fonte.setPixelSize(round(tamanho))
        return fonte

    def tom(self, cor, forca):
        cor = QColor(cor)
        cor.setAlphaF(forca)
        return cor

    def base(self, linha):
        return ALTURA - 30 - (LINHAS - 1 - linha) * LINHA

    def coluna(self, x, de, ate, blocos):
        """Fills the lines from "de" up to "ate" (not included), taking blocks as it needs."""
        linha = de
        while linha + CAPITULAR < ate:
            titulo, texto = next(blocos)
            self.titulo(x, linha, titulo)
            linha = self.bloco(x, linha + 1, ate, texto)
            if linha < ate:
                self.remate(x, linha)
            linha += 1

    def titulo(self, x, linha, texto):
        fonte = self.letra(CORPO * 0.94)
        largura = QFontMetricsF(fonte).horizontalAdvance(texto)
        self.p.setFont(fonte)
        self.p.setPen(self.tom(self.ouro, OURO))
        self.p.drawText(QPointF(x + (COLUNA - largura) / 2, self.base(linha)), texto)

    def bloco(self, x, linha, ate, texto):
        """The initial and the text around it. Returns the next free line."""
        lado = CAPITULAR * LINHA - 8
        cabe = linha + CAPITULAR <= ate
        if cabe:
            self.capitular(x, self.base(linha) - CORPO * 0.86, lado, texto[0])
        palavras, primeira = texto[1:].split(" "), linha
        while palavras and linha < ate:
            recuo = lado + 12 if cabe and linha < primeira + CAPITULAR else 0
            agora, palavras = self.encher(palavras, COLUNA - recuo)
            self.justificar(x + recuo, linha, COLUNA - recuo, agora, ultima=not palavras)
            linha += 1
        return max(linha, primeira + CAPITULAR)

    def encher(self, palavras, largura):
        """As many words as fit, breaking the last one between syllables if needed."""
        espaco, usado, agora = CORPO * 0.26, 0.0, []
        for i, palavra in enumerate(palavras):
            tamanho = self.medida.horizontalAdvance(palavra)
            if usado + tamanho <= largura:
                agora.append(palavra)
                usado += tamanho + espaco
                continue
            # consonant + vowel starts a syllable, good enough for Latin
            for corte in reversed([m.start() for m in re.finditer(r"(?<=[aeiou])[^aeiou\W][aeiou]", palavra)]):
                pedaco = palavra[:corte] + "-"
                if corte > 1 and usado + self.medida.horizontalAdvance(pedaco) <= largura:
                    return [*agora, pedaco], [palavra[corte:], *palavras[i + 1:]]
            return (agora, palavras[i:]) if agora else ([palavra], palavras[i + 1:])
        return agora, []

    def justificar(self, x, linha, largura, palavras, ultima):
        medidas = [self.medida.horizontalAdvance(w) for w in palavras]
        espaco = CORPO * 0.26
        if not ultima and len(palavras) > 1:
            # Beside an initial few words fit. Better a short line than a hole in it.
            espaco = min(CORPO * 0.9, (largura - sum(medidas)) / (len(palavras) - 1))
        self.p.setFont(self.corpo)
        y = self.base(linha)
        for palavra, medida in zip(palavras, medidas):
            # Capitals get a touch of gold, like the ones the scribes went over in red.
            self.p.setPen(self.tom(self.ouro, OURO * 0.8) if palavra[0].isupper()
                          else self.tom(self.azul, TEXTO))
            self.p.drawText(QPointF(x, y), palavra)
            x += medida + espaco

    def remate(self, x, linha):
        """Closes a prayer: a little star between two thin lines."""
        meio, y = x + COLUNA / 2, self.base(linha) - CORPO * 0.3
        self.p.setPen(QPen(self.tom(self.azul, RAMO * 0.8), 1))
        for lado in (-1, 1):
            self.p.drawLine(QPointF(meio + lado * 16, y), QPointF(meio + lado * 78, y))
        self.p.setPen(Qt.NoPen)
        self.p.setBrush(self.tom(self.ouro, OURO))
        self.p.drawPath(estrela(meio, y, 7))

    def capitular(self, x, y, lado, letra):
        """The illuminated initial: a framed square full of vines, and the letter on top."""
        p = self.p
        caixa = QRectF(x, y, lado, lado)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(self.tom(self.ouro, OURO), 1.4))
        p.drawRect(caixa)
        p.setPen(QPen(self.tom(self.ouro, OURO * 0.6), 1))
        p.drawRect(caixa.adjusted(5, 5, -5, -5))

        fonte = self.letra(lado * 0.98)
        contorno = QPainterPath()
        contorno.setFillRule(Qt.WindingFill)
        contorno.addText(0, 0, fonte, letra)
        contorno = contorno.simplified()
        b = contorno.boundingRect()
        escala = min(1, lado * 0.74 / b.width(), lado * 0.74 / b.height())
        p.save()
        # The vines go around the letter, not through it.
        fora = QPainterPath()
        fora.addRect(caixa.adjusted(7, 7, -7, -7))
        desenho = contorno.translated(-b.center())
        p.translate(caixa.center())
        p.scale(escala, escala)
        letra_no_lugar = p.transform().map(desenho)
        p.restore()
        p.save()
        p.setClipPath(fora.subtracted(letra_no_lugar))
        meio = lado / 2
        for i, (cx, cy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            self.voluta(caixa.center().x() + cx * meio * 0.5, caixa.center().y() + cy * meio * 0.5,
                        meio * 0.43, math.pi / 4 + i * math.pi / 2, 1 if i % 2 else -1)
        p.restore()
        p.setPen(Qt.NoPen)
        p.setBrush(self.tom(self.ouro, OURO * 1.25))
        p.drawPath(letra_no_lugar)

    def voluta(self, x, y, raio, giro, sentido, voltas=1.6):
        """A tendril that curls in, with leaves on the outside and a berry at the end."""
        p, passos = self.p, 60
        ponto = lambda k: QPointF(  # noqa: E731
            x + raio * (1 - 0.86 * k) * math.cos(giro + sentido * k * voltas * 2 * math.pi),
            y + raio * (1 - 0.86 * k) * math.sin(giro + sentido * k * voltas * 2 * math.pi))
        caminho = QPainterPath(ponto(0))
        for i in range(1, passos + 1):
            caminho.lineTo(ponto(i / passos))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(self.tom(self.azul, RAMO), 1.5, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(caminho)
        p.setPen(Qt.NoPen)
        p.setBrush(self.tom(self.azul, RAMO * 0.9))
        for i in range(7):
            k = 0.04 + i * 0.085
            a = giro + sentido * k * voltas * 2 * math.pi
            self.folha(ponto(k), a + sentido * 0.9, raio * (0.36 - 0.03 * i))
        p.drawEllipse(ponto(1), raio * 0.09, raio * 0.09)

    def folha(self, onde, angulo, tamanho):
        c, s = math.cos(angulo), math.sin(angulo)
        em = lambda a, b: QPointF(onde.x() + tamanho * (a * c - b * s),  # noqa: E731
                                  onde.y() + tamanho * (a * s + b * c))
        caminho = QPainterPath(onde)
        caminho.quadTo(em(0.45, 0.42), em(1, 0))
        caminho.quadTo(em(0.5, -0.24), onde)
        self.p.drawPath(caminho)

    def videira(self, x):
        """The vine that climbs along the fold, between one page and the next."""
        p, y, lado = self.p, float(ALTURA + 40), 1
        caminho = QPainterPath(QPointF(x, y))
        while y > -40:
            caminho.cubicTo(x + lado * 20, y - 30, x + lado * 20, y - 70, x, y - 100)
            p.setPen(Qt.NoPen)
            p.setBrush(self.tom(self.azul, RAMO * 0.8))
            for passo, virada in ((38, 0.5), (62, -0.6)):
                self.folha(QPointF(x + lado * 14, y - passo),
                           (0 if lado > 0 else math.pi) - lado * virada, 17)
            self.voluta(x - lado * 9, y - 50, 9, 0 if lado < 0 else math.pi, lado, 1.2)
            if self.sorte.random() < 0.4:
                p.setPen(Qt.NoPen)
                p.setBrush(self.tom(self.ouro, OURO))
                p.drawPath(estrela(x, y - 100, 7))
            y -= 100
            lado = -lado
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(self.tom(self.azul, RAMO), 1.4))
        p.drawPath(caminho)


def estrela(x, y, raio):
    c = raio * 0.13
    caminho = QPainterPath(QPointF(x, y - raio))
    for (cx, cy), (px, py) in (((c, -c), (raio, 0)), ((c, c), (0, raio)),
                               ((-c, c), (-raio, 0)), ((-c, -c), (0, -raio))):
        caminho.quadTo(x + cx, y + cy, x + px, y + py)
    return caminho


def main():
    app = QGuiApplication(sys.argv)  # noqa: F841  (fonts need it)
    familia = QFontDatabase.applicationFontFamilies(
        QFontDatabase.addApplicationFont(str(FONTE)))[0]
    imagem = QImage(LARGURA, ALTURA, QImage.Format_ARGB32_Premultiplied)
    imagem.fill(Qt.transparent)
    p = QPainter(imagem)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    pagina = Pagina(p, familia, paleta.carregar())

    outros = cycle(OUTROS)
    direita = LARGURA
    while direita > 0:
        x = direita - PAGINA + MARGEM
        for coluna, canto in enumerate(([MAGNIFICAT], [AVE, SUB_TUUM])):
            onde = x + coluna * (COLUNA + VAO)
            if direita == LARGURA:
                # The corner everyone sees: a whole page, starting from its titles.
                pagina.coluna(onde, 0, COMECO, outros)
                pagina.coluna(onde, COMECO, LINHAS, cycle(canto))
            else:
                pagina.coluna(onde, 0, LINHAS, outros)
        direita -= PAGINA
        pagina.videira(direita)
    p.end()
    imagem.save(str(DESTINO))
    largura, altura = RECORTE
    imagem.copy(LARGURA - largura, ALTURA - altura, largura, altura).save(str(DO_MENU))
    for arquivo in (DESTINO, DO_MENU):
        print(arquivo, arquivo.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
