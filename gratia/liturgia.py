"""The Gospel of the day, for the wallpaper: the readings, the verses and the calendar.

It all comes from tema/liturgia. The only thing that depends on your computer is the country,
because some feasts move to Sunday in one place and not in another.
"""

import json
import re
import shutil
from pathlib import Path

from gratia import paleta

FONTE = paleta.RAIZ / "tema" / "liturgia"
GOTICA = paleta.RAIZ / "arte" / "terminal"
LIVROS = {"Mt": "Matthew", "Mk": "Mark", "Lk": "Luke", "Jn": "John"}
FUSO = Path("/etc/localtime")
PAISES = Path("/usr/share/zoneinfo/zone.tab")


def gerar(contents: Path) -> None:
    """Puts everything Evangelho.qml needs into the wallpaper's contents folder."""
    ui, fontes = contents / "ui", contents / "fonts"
    fontes.mkdir(exist_ok=True)
    for nome in ("calendario.js", "versiculos.js"):
        shutil.copyfile(FONTE / nome, ui / nome)
    for nome in ("ManufacturingConsent.ttf", "ManufacturingConsent-OFL.txt"):
        shutil.copyfile(GOTICA / nome, fontes / nome)
    (ui / "leituras.js").write_text(
        ".pragma library\n// Made by gerar.py from tema/liturgia/evangelhos.txt.\n"
        f"var PAIS = {json.dumps(pais())};\nvar LIVROS = {json.dumps(LIVROS)};\n"
        "// [book, reading, verse]\n"
        f"var LEITURAS = {json.dumps(leituras(), indent=0)};\n", encoding="utf-8")


def leituras() -> dict[str, list[tuple[str, str, str]]]:
    """key -> [(book, chapter:verses, the verse that goes on the wallpaper)]"""
    tudo = {}
    for linha in (FONTE / "evangelhos.txt").read_text(encoding="utf-8").splitlines():
        linha = linha.split("#")[0].strip()
        if not linha or linha.startswith("["):
            continue
        chave, resto = linha.split(": ", 1)
        tudo[chave] = []
        for leitura in resto.split(" | "):
            referencia, verso = leitura.split(" > ")
            livro, trecho = referencia.split(" ", 1)
            if ":" not in verso:
                verso = f"{_capitulo(trecho, int(verso.split('-')[0]))}:{verso}"
            tudo[chave].append((livro, trecho, verso))
    return tudo


def _capitulo(trecho: str, verso: int) -> int:
    """Which chapter of the reading has this verse. Most readings have only one."""
    capitulo = None
    for parte in re.split("[,;]", trecho):
        inicio, _, fim = parte.partition("-")
        if ":" in inicio:
            capitulo, inicio = inicio.split(":")
        if ":" in fim:
            ultimo, fim = fim.split(":")
            if verso >= int(inicio):
                return int(capitulo)
            capitulo = ultimo
            if verso <= int(fim):
                return int(ultimo)
        elif int(inicio) <= verso <= int(fim or inicio):
            return int(capitulo)
    raise ValueError(f"{verso} não está em {trecho}")


def pais(fuso: Path = FUSO, paises: Path = PAISES) -> str:
    """The country of the computer's time zone, like "BR", or "" if there's no way to tell."""
    try:
        caminho = str(fuso.resolve())
        nome = caminho.split("/zoneinfo/", 1)[1]
        for linha in paises.read_text(encoding="utf-8").splitlines():
            campos = linha.split("\t")
            if len(campos) > 2 and campos[2] == nome:
                return campos[0]
    except (OSError, IndexError):
        pass
    return ""
