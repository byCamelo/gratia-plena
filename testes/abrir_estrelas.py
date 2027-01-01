"""Opens the stars of the menu icon at different times and prints how many are gold, as JSON.

Usage: abrir_estrelas.py PACKAGE_FOLDER [IMAGE]
"""

import json
import math
import sys
from pathlib import Path

from PySide6.QtCore import QDate, QDateTime, QTime, QUrl
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest

COMUM, FESTA = QDate(2027, 2, 3), QDate(2027, 1, 1)


def main(pacote, imagem=None):
    app = QGuiApplication(sys.argv[:1])
    avisos, saida = [], {}
    vista = QQuickView()
    vista.engine().warnings.connect(lambda ws: avisos.extend(w.toString() for w in ws))
    vista.setColor(QColor("black"))
    vista.setInitialProperties({"agora": QDateTime(COMUM, QTime(10, 0)), "ritmo": 20,
                                "width": 96, "height": 96})
    vista.setSource(QUrl.fromLocalFile(str(Path(pacote, "contents/ui/Estrelas.qml"))))
    raiz = vista.rootObject()
    vista.show()

    def ver(dia, hora, minuto, espera=150):
        raiz.setProperty("agora", QDateTime(dia, QTime(hora, minuto)))
        QTest.qWait(espera)
        return int(raiz.property("acesas"))

    def acesas():
        """What it says, and what's really painted: the stars with a gold center."""
        foto = vista.grabWindow()
        lado = foto.width() / 96
        pintadas = sum(QColor(foto.pixel(int((48 + 41.6 * math.sin(i * math.pi / 6)) * lado),
                                         int((48 - 41.6 * math.cos(i * math.pi / 6)) * lado))).red() > 120
                       for i in range(12))
        return [int(raiz.property("acesas")), pintadas]

    QTest.qWait(100)
    saida["dia comum"] = acesas()
    ver(FESTA, 10, 0)
    saida["festa"] = acesas()
    if imagem:
        vista.grabWindow().save(imagem)
    ver(COMUM, 10, 0)
    saida["angelus"] = [ver(COMUM, 12, 0, 30)] + [ver(COMUM, 12, 0, 30) for _ in range(12)]
    ver(COMUM, 12, 5)
    saida["depois do angelus"] = acesas()
    ver(FESTA, 11, 59)
    saida["angelus em dia de festa"] = ver(FESTA, 12, 0, 40)
    print(json.dumps({**saida, "avisos": avisos}))
    del app


main(*sys.argv[1:])
