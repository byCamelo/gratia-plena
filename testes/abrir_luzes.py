"""Puts Luzes.qml next to a fake list of apps and measures the light, as JSON.

Usage: abrir_luzes.py PACKAGE_FOLDER
"""

import json
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QMetaObject, QUrl, Q_ARG
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem, QQuickView
from PySide6.QtTest import QTest

FALSOS = {
    "org.kde.ksvg": ("FrameSvgItem 1.0 FrameSvgItem.qml", "FrameSvgItem", """import QtQuick
Item { property string imagePath; property string prefix }
"""),
    "org.kde.kirigami": ("singleton Units 1.0 Units.qml", "Units", """pragma Singleton
import QtQuick
QtObject { property int longDuration: 200 }
"""),
}
CENA = """import QtQuick
import org.kde.ksvg as KSvg
Item {
    width: 200; height: 48
    property bool ligadas: false
    function por(estado) { botao.createObject(lista, { estado: estado }); }
    Component {
        id: botao
        Item {
            objectName: "botao"
            property string estado
            property bool mouse: false
            width: 48; height: 48
            KSvg.FrameSvgItem {
                anchors.fill: parent
                imagePath: "widgets/tasks"
                property bool isHovered: parent.mouse
                property string basePrefix: parent.estado
            }
        }
    }
    Item {
        property alias taskList: lista
        Row { id: lista; property int stripeCount: 1 }
    }
    Loader { id: luzes; active: parent.ligadas; source: "FONTE" }
}
"""


def main(pacote):
    app = QGuiApplication(sys.argv[:1])
    avisos, saida = [], {}
    with tempfile.TemporaryDirectory() as pasta:
        for modulo, (linha, tipo, texto) in FALSOS.items():
            onde = Path(pasta, *modulo.split("."))
            onde.mkdir(parents=True)
            onde.joinpath("qmldir").write_text(f"module {modulo}\n{linha}\n")
            onde.joinpath(f"{tipo}.qml").write_text(texto)
        fonte = QUrl.fromLocalFile(str(Path(pacote, "contents/ui/Luzes.qml"))).toString()
        Path(pasta, "cena.qml").write_text(CENA.replace("FONTE", fonte))
        vista = QQuickView()
        vista.engine().addImportPath(pasta)
        vista.engine().warnings.connect(lambda ws: avisos.extend(w.toString() for w in ws))
        vista.setSource(QUrl.fromLocalFile(str(Path(pasta, "cena.qml"))))
        vista.show()
        raiz = vista.rootObject()
        postos = []

        def por(estado):
            QMetaObject.invokeMethod(raiz, "por", Q_ARG("QVariant", estado))
            return next(i for i in raiz.findChildren(QQuickItem, "botao") if i not in postos)

        def medir(botao):
            """What's drawn behind the app: the light's strength and the line's width."""
            luz, traco = botao.childItems()[0].childItems()[0].childItems()
            return [round(luz.opacity(), 2), traco.width()]

        def seguir(botao, vezes=14):
            passos = []
            for _ in range(vezes):
                QTest.qWait(50)
                passos.append(medir(botao))
            return passos

        primeiro = por("")
        postos.append(primeiro)
        raiz.setProperty("ligadas", True)
        QTest.qWait(50)
        saida["parado"] = medir(primeiro)
        primeiro.setProperty("estado", "focus")
        saida["acende"] = seguir(primeiro)
        primeiro.setProperty("estado", "normal")
        saida["apaga"] = seguir(primeiro)
        primeiro.setProperty("mouse", True)
        saida["mouse"] = seguir(primeiro)[-1]
        # an app that wasn't on the panel yet
        novo = por("focus")
        saida["novo"] = seguir(novo)
        desenhos = lambda: [b.childItems()[0].property("imagePath") for b in (primeiro, novo)]
        saida["desenhos"] = [desenhos()]
        raiz.setProperty("ligadas", False)
        QTest.qWait(50)
        saida["desenhos"].append(desenhos())
        print(json.dumps({**saida, "avisos": avisos}))
    del app


main(*sys.argv[1:])
