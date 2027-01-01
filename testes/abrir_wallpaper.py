"""Opens a wallpaper package outside Plasma, with the real WallpaperItem, and reports what
happens to "loading" as JSON. test_wallpaper.py runs it in a separate process.

Usage: abrir_wallpaper.py PACKAGE WIDTH HEIGHT SECONDS [FIFO IMAGE] [--configuracao JSON...]

Ends when "loading" is false and the scene is settled (or doesn't exist), or after SECONDS.
If an image in the package is a FIFO, it only finishes loading when this program writes
IMAGE to it, right after "loading" turns false. That's how I fake a stuck image.

With more than one configuration, the others replace the first, one at a time, once the
scene is ready. "vistas" tells what the wallpaper showed with each of them.
"""

import argparse
import ctypes
import json
import os
import sys
import threading
import time
from pathlib import Path

import shiboken6
from PySide6.QtCore import QObject, QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlPropertyMap
from PySide6.QtQuick import QQuickView


LIMITE = 5000  # the Timer that lets go of the splash screen


def configuracao(valores):
    """A KConfigPropertyMap, the only type "configuration" accepts. It only exists in C++, so I
    call the library's constructor by brute force, with an empty skeleton, and fill it in here.
    """
    nucleo = ctypes.CDLL("libKF6ConfigCore.so.6")
    qml = ctypes.CDLL("libKF6ConfigQml.so.6")
    texto_vazio = ctypes.create_string_buffer(24)  # a null QString is all zeros
    # Plenty of room: both objects are much smaller. They live until the process ends.
    memoria = [ctypes.create_string_buffer(1024) for _ in range(2)]
    esqueleto, mapa = (ctypes.c_void_p(ctypes.addressof(m)) for m in memoria)
    nucleo._ZN19KCoreConfigSkeletonC1ERK7QStringP7QObject(esqueleto, texto_vazio, None)
    qml._ZN18KConfigPropertyMapC1EP19KCoreConfigSkeletonP7QObject(mapa, esqueleto, None)
    objeto = shiboken6.wrapInstance(mapa.value, QQmlPropertyMap)
    for chave, valor in valores.items():
        objeto.insert(chave, valor)
    return objeto, memoria


def main(pacote, largura, altura, segundos, fifo, imagem, configuracoes):
    app = QGuiApplication([])
    vista = QQuickView()
    if largura > 0:  # otherwise the item ends up with zero size
        vista.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
        vista.resize(largura, altura)
    mapas = [configuracao(valores) for valores in configuracoes]
    vista.setInitialProperties({"configuration": mapas[0][0]})
    inicio = time.monotonic()
    vista.setSource(QUrl.fromLocalFile(str(Path(pacote) / "contents/ui/main.qml")))
    raiz = vista.rootObject()
    if raiz is None:
        sys.exit("; ".join(erro.toString() for erro in vista.errors()))
    # If a file in the package is broken there's no scene: just main.qml, empty.
    def cena():
        """Looked up every time: switching places swaps the whole scene."""
        return next((o for o in raiz.findChildren(QObject)
                     if o.property("resolvida") is not None), None)

    def estado():
        atual = cena()
        return {"segundos": time.monotonic() - inicio, "loading": raiz.property("loading"),
                "cena": atual is not None,
                "resolvida": atual is not None and atual.property("resolvida"),
                # an image only has a size of its own once it's loaded
                "mostra": any(o.inherits("QQuickImage") and o.property("visible")
                              and o.property("implicitWidth") > 1
                              for o in raiz.findChildren(QObject))}

    def vista_agora():
        """Is the clock on screen? Is the scene's next step set up?"""
        objetos = raiz.findChildren(QObject)
        return {"relogio": any(o.inherits("QQuickText") for o in objetos),
                "passo": any(o.inherits("QQmlTimer") and o.property("running")
                             and o.property("interval") != LIMITE for o in objetos)}

    historico, vistas = [estado()], []

    def conferir():
        novo = estado()
        antes = historico[-1]
        if any(novo[campo] != antes[campo] for campo in ("loading", "resolvida", "mostra")):
            historico.append(novo)
            if fifo and antes["loading"] and not novo["loading"]:
                threading.Thread(target=lambda: Path(fifo).write_bytes(
                    Path(imagem).read_bytes()), daemon=True).start()
        pronta = novo["resolvida"] or not novo["cena"]
        if (pronta and not novo["loading"]) or novo["segundos"] > segundos:
            vistas.append(vista_agora())
            if len(vistas) < len(mapas):  # the effect of the swap shows up on the next round
                raiz.setProperty("configuration", mapas[len(vistas)][0])
                return
            print(json.dumps({"wallpaper_item": raiz.inherits("WallpaperItem"),
                              "historico": historico, "vistas": vistas}), flush=True)
            os._exit(0)  # a read stuck on the FIFO wouldn't let it exit the normal way

    relogio = QTimer(interval=10)
    relogio.timeout.connect(conferir)
    relogio.start()
    app.exec()


if __name__ == "__main__":
    opcoes = argparse.ArgumentParser()
    opcoes.add_argument("pacote")
    opcoes.add_argument("largura", type=int)
    opcoes.add_argument("altura", type=int)
    opcoes.add_argument("segundos", type=float)
    opcoes.add_argument("fifo", nargs="?")
    opcoes.add_argument("imagem", nargs="?")
    opcoes.add_argument("--configuracao", dest="configuracoes", type=json.loads, nargs="+",
                        default=[{"Relogio": True, "HoraFixa": 840}])
    main(**vars(opcoes.parse_args()))
