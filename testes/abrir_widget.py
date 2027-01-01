"""Opens a widget's main.qml with a fake Plasma, clicks on it and reports what happened.

Usage: abrir_widget.py PACKAGE_FOLDER
"""

import json
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import (Property, QAbstractListModel, QByteArray, QEnum, QModelIndex,
                            QObject, QPoint, Qt, QUrl, Signal)
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import (QmlAttached, QmlNamedElement, QmlUncreatable, QQmlPropertyMap,
                           qmlRegisterType)
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest
from enum import Enum

QML_IMPORT_NAME = "org.kde.plasma.plasmoid"
QML_IMPORT_MAJOR_VERSION = 1

# What only exists inside Plasma: module -> type -> QML.
FALSOS = {
    "org.kde.plasma.plasmoid": {"PlasmoidItem": """import QtQuick
Item {
    id: item
    property bool expanded: false
    property bool hideOnWindowDeactivate
    property string toolTipMainText
    property string toolTipSubText
    property Component compactRepresentation
    property Component fullRepresentation
    property Component preferredRepresentation
    property alias representacao: carregador.item
    Loader {
        id: carregador
        anchors.fill: parent
        sourceComponent: item.preferredRepresentation ?? item.compactRepresentation
    }
}
"""},
    "org.kde.plasma.core": {"Types": """import QtQuick
QtObject {
    enum Fundo { NoBackground }
    enum Estado { PassiveStatus, HiddenStatus }
}
"""},
    "org.kde.plasma.private.kicker": {
        "RootModel": """import QtQuick
QtObject {
    property bool autoPopulate
    property var appletInterface
    property bool flat
    property bool sorted
    property bool showSeparators
    property bool showRootSeparator
    property bool showTopLevelItems
    property bool showAllApps
    property bool showAllAppsCategorized
    property bool showRecentApps
    property bool showRecentDocs
    property bool showPowerSession
    property bool showFavoritesPlaceholder
    property QtObject favoritesModel: QtObject {
        function initForClient(cliente) {}
        function portOldFavorites(favoritos) {}
    }
}
""",
        "RunnerModel": """import QtQuick
QtObject {
    property var appletInterface
    property var favoritesModel
    property bool mergeResults
}
""",
        "SystemModel": "import QtQuick\nQtObject {}\n"},
    "org.kde.plasma.private.mpris": {},
}


class Anexo(QObject):
    """What the widgets read from Plasmoid."""

    todos = []

    def __init__(self, dono):
        super().__init__(dono)
        Anexo.todos.append(self)
        self.config = QQmlPropertyMap(self)
        self.config.insert({"cliente": "", "favoritos": [], "favoritosPostos": False})

    configuration = Property(QObject, lambda self: self.config, constant=True)
    id = Property(int, lambda self: 1, constant=True)
    backgroundHints = Property(int, lambda self: 0, lambda self, valor: None)
    status = Property(int, lambda self: 0, lambda self, valor: None)
    vizinhos, mudou = 0, Signal()
    containment = Property("QVariant", lambda self: {
        "applets": list(range(1 + Anexo.vizinhos)), "corona": {"editMode": False}}, notify=mudou)


@QmlNamedElement("Plasmoid")
@QmlUncreatable("só como propriedade anexada")
@QmlAttached(Anexo)
class Plasmoid(QObject):
    @staticmethod
    def qmlAttachedProperties(_, dono):
        return Anexo(dono)


class PlaybackStatus(QObject):
    @QEnum
    class Status(Enum):
        Unknown, Stopped, Playing, Paused = range(4)


class LoopStatus(QObject):
    @QEnum
    class Status(Enum):
        Unknown, NoRepeat, Playlist, Track = range(4)


class Aparelho(QObject):
    def __init__(self, nome):
        super().__init__()
        self.nome = nome

    identity = track = Property(str, lambda self: self.nome, constant=True)


class Mpris2Model(QAbstractListModel):
    """Row 0 is the automatic choice: it shows one of the apps from the other rows."""

    mudou = Signal()
    aparelhos, automatico, atual = [], None, None

    def __init__(self, dono=None):
        super().__init__(dono)
        Mpris2Model.atual = self
        self.indice = 0

    def linhas(self):
        return [self.automatico, *self.aparelhos]

    def rowCount(self, _=QModelIndex()):
        return len(self.linhas())

    def roleNames(self):
        return {Qt.UserRole + 1: QByteArray(b"container")}

    def data(self, indice, papel):
        return self.linhas()[indice.row()] if papel == Qt.UserRole + 1 else None

    def _escolher(self, indice):
        self.indice = indice
        self.mudou.emit()

    currentIndex = Property(int, lambda self: self.indice, _escolher, notify=mudou)
    currentPlayer = Property(QObject, lambda self: self.linhas()[self.indice], notify=mudou)


def abrir(vista, pacote):
    with tempfile.TemporaryDirectory() as pasta:
        for modulo, tipos in FALSOS.items():
            onde = Path(pasta, *modulo.split("."))
            onde.mkdir(parents=True)
            onde.joinpath("qmldir").write_text(
                f"module {modulo}\n" + "".join(f"{t} 1.0 {t}.qml\n" for t in tipos))
            for tipo, texto in tipos.items():
                onde.joinpath(f"{tipo}.qml").write_text(texto)
        vista.engine().addImportPath(pasta)
        vista.setSource(QUrl.fromLocalFile(str(Path(pacote, "contents/ui/main.qml"))))
    raiz = vista.rootObject()
    vista.setResizeMode(QQuickView.SizeRootObjectToView)
    vista.resize(460, 92)
    vista.show()
    QTest.qWait(200)
    return raiz


def usar_popup(vista, raiz):
    """Each click, and how the widget ended up: open or closed."""
    meio, passos = QPoint(vista.width() // 2, vista.height() // 2), []
    for popup_fecha_ao_perder_o_foco in (False, True, False, False):
        QTest.mousePress(vista, Qt.LeftButton, Qt.NoModifier, meio)
        if popup_fecha_ao_perder_o_foco:
            raiz.setProperty("expanded", False)
        QTest.mouseRelease(vista, Qt.LeftButton, Qt.NoModifier, meio)
        passos.append(raiz.property("expanded"))
    return passos


def trocar_fontes(raiz):
    """automatic -> the rows four clicks go through, and the app on each one."""
    modelo, passeios = Mpris2Model.atual, {}
    for escolhido in modelo.aparelhos:
        Mpris2Model.automatico = escolhido
        modelo.beginResetModel()
        modelo.endResetModel()
        modelo._escolher(0)
        QTest.qWait(20)
        passeios[escolhido.nome] = []
        for _ in range(4):
            raiz.property("representacao").trocarFonte.emit()
            passeios[escolhido.nome].append([modelo.indice, modelo.currentPlayer.nome])
    return passeios


def parar_a_musica(vista, raiz):
    """Whether the panel's window is there: with music, without it and with it again."""
    modelo, visto = Mpris2Model.atual, {}
    for vizinhos in (0, 2):
        Anexo.vizinhos = vizinhos
        for anexo in Anexo.todos:
            anexo.mudou.emit()
        passos = []
        for tocando in (True, False, True):
            modelo.automatico = modelo.aparelhos[0] if tocando else None
            modelo._escolher(0)
            QTest.qWait(50)
            passos.append(vista.isVisible())
        visto["sozinho" if vizinhos == 0 else "acompanhado"] = passos
    return visto


def main(pacote):
    app = QGuiApplication(sys.argv[:1])
    for tipo in (PlaybackStatus, LoopStatus, Mpris2Model):
        qmlRegisterType(tipo, "org.kde.plasma.private.mpris", 1, 0, tipo.__name__)
    avisos = []
    vista = QQuickView()
    vista.engine().warnings.connect(lambda ws: avisos.extend(w.toString() for w in ws))
    player = Path(pacote).name == "gratiaplena.player"
    if player:
        Mpris2Model.aparelhos = [Aparelho(nome) for nome in "ABC"]
        Mpris2Model.automatico = Mpris2Model.aparelhos[0]
    raiz = abrir(vista, pacote)
    feito = trocar_fontes(raiz) if player else usar_popup(vista, raiz)
    painel = parar_a_musica(vista, raiz) if player else None
    print(json.dumps({"avisos": avisos, "feito": feito, "painel": painel}))
    app.quit()


main(sys.argv[1])
