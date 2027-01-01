"""Opens the menu off screen, with fake apps, and uses it with the keyboard and the mouse.

Usage: abrir_menu.py PACKAGE_FOLDER [IMAGE]
"""

import json
import sys
from pathlib import Path

from PySide6.QtCore import (Property, QAbstractListModel, QByteArray, QModelIndex, QObject,
                            QPointF, Qt, QTimer, QUrl, Signal, Slot)
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest

PAPEIS = {Qt.DisplayRole: b"display", Qt.DecorationRole: b"decoration",
          Qt.UserRole + 1: b"favoriteId", Qt.UserRole + 2: b"group"}
FEITO = []


class Modelo(QAbstractListModel):
    mudou = Signal()

    def __init__(self, nome, linhas, filhos=()):
        super().__init__()
        self.nome, self.linhas, self.filhos = nome, linhas, filhos
        self.marcados = {linha[2] for linha in linhas}

    def rowCount(self, _=QModelIndex()):
        return len(self.linhas)

    def data(self, indice, papel):
        chaves = list(PAPEIS)
        return self.linhas[indice.row()][chaves.index(papel)] if papel in chaves else None

    def roleNames(self):
        return {papel: QByteArray(nome) for papel, nome in PAPEIS.items()}

    count = Property(int, lambda self: len(self.linhas), notify=mudou)
    favoritesModel = Property(QObject, lambda self: self.favoritos, constant=True)
    favoritos = None

    def recomecar(self, filhos):
        """Like Kicker when the system's apps change: the children become different ones."""
        self.beginResetModel()
        self.velhos, self.filhos = self.filhos, filhos
        self.endResetModel()

    @Slot(int, result=QObject)
    def modelForRow(self, linha):
        return self.filhos[linha]

    @Slot(int, str, "QVariant", result=bool)
    def trigger(self, linha, _acao, _argumento):
        FEITO.append(f"{self.nome} {self.linhas[linha][0]}")
        return True

    @Slot(str, result=bool)
    def isFavorite(self, ident): return ident in self.marcados

    @Slot(str)
    def addFavorite(self, ident): FEITO.append(f"favoritar {ident}")

    @Slot(str)
    def removeFavorite(self, ident): FEITO.append(f"desfavoritar {ident}")


class Busca(Modelo):
    """Answers a bit later and, until then, shows what it found for the previous text."""

    andou = Signal()
    pergunta, procurando = "", False

    def _perguntar(self, texto):
        if texto != self.pergunta:
            self.pergunta, self.procurando = texto, True
            FEITO.append(f"busca {texto}")
            self.andou.emit()
            QTimer.singleShot(30, lambda: self._responder(texto))

    def _responder(self, texto):
        if texto != self.pergunta:
            return
        achados, = self.filhos
        achados.beginResetModel()
        achados.linhas = [linha(f"{texto} 1", "folder", "Aplicativos"),
                          linha(f"{texto} 2", "folder", "Arquivos")] if texto else []
        achados.endResetModel()
        achados.mudou.emit()
        self.procurando = False
        self.andou.emit()

    query = Property(str, lambda self: self.pergunta, _perguntar, notify=andou)
    querying = Property(bool, lambda self: self.procurando, notify=andou)


def linha(nome, icone, grupo=""):
    return (nome, icone, nome.lower(), grupo)


def main(pacote, imagem=None):
    app = QGuiApplication(sys.argv[:1])
    QIcon.setThemeName("breeze-dark")
    favoritos = Modelo("favorito", [linha(n, "folder") for n in
                                    ("Firefox", "Konsole", "Discord", "Steam", "Dolphin")])
    jogos = Modelo("jogo", [linha("Steam", "folder"), linha("Outro", "folder")])
    aplicativos = Modelo("categoria", [linha("Todos", "folder"), linha("Jogos", "folder")],
                         [favoritos, jogos])
    aplicativos.favoritos = favoritos
    achados = Modelo("achado", [])
    busca = Busca("busca", [linha("x", "")], [achados])
    sessao = Modelo("sessao", [("Bloquear", "", "lock-screen", ""), ("Estranho", "", "outro", ""),
                               ("Desligar", "", "shutdown", "")])
    avisos = []
    vista = QQuickView()
    vista.engine().warnings.connect(lambda ws: avisos.extend(w.toString() for w in ws))
    vista.setInitialProperties({"aplicativos": aplicativos, "busca": busca, "sessao": sessao,
                                "nome": "Fulano"})
    vista.setSource(QUrl.fromLocalFile(str(Path(pacote, "contents/ui/Menu.qml"))))
    raiz = vista.rootObject()
    vista.setResizeMode(QQuickView.SizeRootObjectToView)
    vista.show()
    vista.requestActivate()
    QTest.qWait(350)
    raiz.fechar.connect(lambda: FEITO.append("fechou"))

    def itens(item):
        for filho in item.childItems():
            yield filho
            yield from itens(filho)

    def tecla(*codigos):
        for codigo in codigos:
            QTest.keyClick(vista, codigo)
            QTest.qWait(20)

    def clicar(prova):
        item = next(i for i in itens(raiz) if prova(i))
        QTest.mouseClick(vista, Qt.LeftButton, Qt.NoModifier, item.mapToScene(
            QPointF(item.width() / 2, item.height() / 2)).toPoint())
        QTest.qWait(30)

    def categorias():
        """Name and icon of each row in the left column."""
        for item in itens(raiz):
            if item.metaObject().indexOfProperty("linha") >= 0 and item.isVisible():
                partes = list(itens(item))
                yield [next(p.property(nome) for p in partes
                            if p.metaObject().indexOfProperty(tem) >= 0)
                       for nome, tem in (("text", "elide"), ("source", "isMask"))]

    # favorites: right, down, Enter -> the only one in the second row
    tecla(Qt.Key_Down, Qt.Key_Return)
    # the games are two tabs ahead
    tecla(Qt.Key_Tab, Qt.Key_Tab, Qt.Key_Right, Qt.Key_Return)
    # the apps change with the menu open on games, but the number of categories doesn't
    antes = sorted(categorias())
    aplicativos.recomecar([Modelo("aplicativo", [linha("Kate", "folder")]),
                           Modelo("jogo novo", [linha("Xadrez", "folder")])])
    QTest.qWait(50)
    depois = sorted(categorias())
    tecla(Qt.Key_Return)
    for letra in "Kat":
        QTest.keyClick(vista, letra)
    QTest.qWait(50)
    if imagem:
        vista.grabWindow().save(imagem)
    tecla(Qt.Key_Down, Qt.Key_Return, Qt.Key_Escape, Qt.Key_Escape)
    # Enter before the answer: waits for it. And if the text changes, gives up
    QTest.keyClick(vista, "q")
    tecla(Qt.Key_Return)
    QTest.qWait(60)
    QTest.keyClick(vista, "w")
    QTest.keyClick(vista, Qt.Key_Return)
    QTest.keyClick(vista, "e")
    QTest.qWait(60)
    tecla(Qt.Key_Escape)
    clicar(lambda i: i.property("simbolos") is not None and i.isVisible()
           and i.property("index") == 2)
    visiveis = [i.property("index") for i in itens(raiz)
                if i.property("simbolos") is not None and i.isVisible()]
    print(json.dumps({"feito": FEITO, "sessao": visiveis, "categorias": [antes, depois], "avisos": avisos}))
    app.quit()


main(*sys.argv[1:])
