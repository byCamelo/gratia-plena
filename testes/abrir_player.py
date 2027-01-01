"""Opens the mini player off screen, clicks on it and prints what happened, as JSON.

Usage: abrir_player.py PACKAGE_FOLDER [track [duration position]]   (in microseconds)
"""

import json
import sys
from pathlib import Path

from PySide6.QtCore import Q_ARG, Property, QObject, QPoint, QPointF, Qt, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem, QQuickView
from PySide6.QtTest import QTest


class Tocador(QObject):
    mudou = Signal()

    def __init__(self, faixa, duracao, lugar):
        super().__init__()
        self.faixa, self.duracao, self.lugar, self.chamadas = faixa, duracao, lugar, []

    def fixo(tipo, valor):
        return Property(tipo, lambda self: valor, constant=True)

    track = Property(str, lambda self: self.faixa, notify=mudou)
    artist = fixo(str, "Artista")
    album = fixo(str, "Álbum")
    artUrl = fixo(str, "")
    length = Property(float, lambda self: self.duracao, constant=True)
    iconName = identity = fixo(str, "spotify")
    canGoNext = canGoPrevious = canPlay = canPause = canSeek = canControl = fixo(bool, True)

    def _mover(self, valor):
        self.lugar = valor
        self.chamadas.append("position")
        self.mudou.emit()

    position = Property(float, lambda self: self.lugar, _mover, notify=mudou)

    def _por(nome):
        def por(self, valor):
            setattr(self, "_" + nome, valor)
            self.chamadas.append(f"{nome} {round(valor, 2)}")
            self.mudou.emit()
        return por

    _shuffle, _volume = False, 0.6
    shuffle = Property(bool, lambda self: self._shuffle, _por("shuffle"), notify=mudou)
    volume = Property(float, lambda self: self._volume, _por("volume"), notify=mudou)

    @Slot()
    def Next(self): self.chamadas.append("Next")

    @Slot()
    def Previous(self): self.chamadas.append("Previous")

    @Slot()
    def PlayPause(self): self.chamadas.append("PlayPause")

    @Slot()
    def Raise(self): self.chamadas.append("Raise")

    @Slot()
    def updatePosition(self): pass


def main(pacote, faixa="", duracao="240000000", lugar="60000000"):
    app = QGuiApplication(sys.argv[:1])
    avisos = []
    vista = QQuickView()
    vista.engine().warnings.connect(lambda ws: avisos.extend(w.toString() for w in ws))
    tocador = Tocador(faixa, float(duracao), float(lugar))
    vista.setInitialProperties({"tocador": tocador, "tocando": True, "fontes": 2})
    vista.setSource(QUrl.fromLocalFile(str(Path(pacote, "contents/ui/Player.qml"))))
    raiz = vista.rootObject()
    vista.setResizeMode(QQuickView.SizeRootObjectToView)
    vista.resize(int(raiz.property("implicitWidth")), int(raiz.property("implicitHeight")))
    vista.show()
    QTest.qWait(200)

    textos = [i.property("text") for i in raiz.findChildren(QQuickItem)
              if i.metaObject().indexOfProperty("elide") >= 0 and i.isVisible()]
    largura = vista.width()
    if faixa:
        # The buttons say who they are by their icon, and the rest by name.
        def meio(item):
            return item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()
        icones = {i.property("icone"): meio(i) for i in raiz.findChildren(QQuickItem)
                  if i.property("icone")}
        raiz.repetir.connect(lambda: tocador.chamadas.append("repetir"))
        raiz.trocarFonte.connect(lambda: tocador.chamadas.append("trocar"))
        nomes = {i.objectName(): meio(i) for i in raiz.findChildren(QQuickItem) if i.objectName()}
        for ponto in (icones["media-skip-forward-symbolic"],
                      icones["media-playback-pause-symbolic"],
                      icones["media-skip-backward-symbolic"],
                      icones["media-playlist-shuffle-symbolic"],
                      icones["media-playlist-repeat-symbolic"],
                      icones["audio-volume-high-symbolic"],  # mutes
                      icones["audio-volume-high-symbolic"],  # and back
                      nomes["fonte"],                        # the app the sound comes from
                      nomes["andamento"] + QPoint(20, 0), nomes["pintura"]):
            QTest.mouseClick(vista, Qt.LeftButton, Qt.NoModifier, ponto)
            QTest.qWait(30)
        raiz.metaObject().invokeMethod(raiz, "mudarVolume", Q_ARG("QVariant", 0.9))
    letreiro = next((i for i in raiz.findChildren(QQuickItem)
                     if i.property("volta") is not None and i.property("texto") == faixa), None)
    rolagem = None
    if letreiro and faixa:
        fita = next(i for i in letreiro.findChildren(QQuickItem) if i.property("spacing") == 44)
        letreiro.setProperty("andando", True)
        QTest.qWait(2400 if letreiro.property("sobra") else 50)
        rolagem = {"sobra": letreiro.property("sobra"), "andou": fita.x() < 0}
        tocador.faixa = "Curta"
        tocador.mudou.emit()
        QTest.qWait(50)
        rolagem["depois"] = fita.x()
    regua = [i for i in raiz.findChildren(QQuickItem) if i.property("antes") is not None]
    repetir = [i for i in raiz.findChildren(QQuickItem)
               if str(i.property("icone")).startswith("media-playlist-repeat")]
    folga = (regua[0].mapToScene(QPointF(0, 0)).x()
             - repetir[0].mapToScene(QPointF(repetir[0].width(), 0)).x()) if regua else None
    andamento = next((i for i in raiz.findChildren(QQuickItem)
                      if i.property("pode") is not None), None)
    print(json.dumps({"largura": largura, "textos": textos, "avisos": avisos,
                      "chamadas": tocador.chamadas, "rolagem": rolagem, "folga": folga,
                      "fracao": andamento and andamento.property("fracao")}))
    app.quit()


main(*sys.argv[1:])
