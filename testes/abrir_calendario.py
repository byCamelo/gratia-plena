"""Opens the calendar off screen, flips through the months and prints what it showed, as JSON.

Usage: abrir_calendario.py PACKAGE_FOLDER
"""

import json
import sys
from pathlib import Path

from PySide6.QtCore import QDate, QDateTime, QLocale, QMetaObject, QTime, QUrl, Q_ARG
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest

NOMES = {"Matutinum", "Laudes", "Sexta", "Vesperæ", "Completorium"}


def itens(item):
    """Every item in the order it appears. The ones in a Repeater only have a visual parent."""
    for filho in item.childItems():
        yield filho
        yield from itens(filho)


def main(pacote):
    app = QGuiApplication(sys.argv[:1])
    QLocale.setDefault(QLocale(QLocale.English, QLocale.UnitedStates))
    avisos = []
    vista = QQuickView()
    vista.engine().warnings.connect(lambda ws: avisos.extend(w.toString() for w in ws))
    dia = QDate(2026, 12, 31)
    vista.setInitialProperties({"agora": QDateTime(dia, QTime(13, 40))})
    vista.setSource(QUrl.fromLocalFile(str(Path(pacote, "contents/ui/Calendario.qml"))))
    raiz = vista.rootObject()
    vista.show()

    def textos():
        return [i.property("text") for i in itens(raiz) if i.property("text")]

    titulos, dias = [], []
    for quanto in (0, 1, -2):
        if quanto:
            QMetaObject.invokeMethod(raiz, "mudar", Q_ARG("QVariant", quanto))
        QTest.qWait(50)
        titulos.append(next(t for t in textos() if " 202" in t and "," not in t))
        dias.append([t for t in textos() if t.isdigit()])
    horas = []
    for hora, minuto in ((3, 0), (5, 30), (11, 0), (17, 30), (23, 59)):
        raiz.setProperty("agora", QDateTime(dia, QTime(hora, minuto)))
        QTest.qWait(20)
        horas += [t for t in textos() if t in NOMES]
    print(json.dumps({"titulos": titulos, "dias": dias, "horas": horas, "avisos": avisos}))
    app.quit()


main(sys.argv[1])
