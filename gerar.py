#!/usr/bin/env python3
"""Builds every theme file into build/. Nothing on your system gets touched here.

Usage: gerar.py [destination]   (defaults to build/)

Each output folder is wiped and rebuilt from scratch. That's why a custom destination is
only accepted if it has nothing but stuff this script made. Better to refuse than to
delete someone else's files.
"""

import shutil
import sys
from pathlib import Path

from gratia import (esquema_de_cores, estilo_do_plasma, estilo_dos_programas, fonte_do_relogio, icones,
                    janelas, movimento, paleta, sistema, tema_global, terminal, wallpaper, widgets)

PADRAO = paleta.RAIZ / "build"

# Folders the generators fill up...
PASTAS = [*sistema.PASTAS_DO_TEMA, sistema.FONTES, sistema.LANCADORES, sistema.ESTILO]
# ...and what's ours inside them. Other themes use folders with the same names, so we
# can't just nuke everything.
NOSSOS = [
    "barra.js",
    f"color-schemes/{tema_global.ESQUEMA}.colors",
    f"plasma/desktoptheme/{estilo_do_plasma.ID}",
    f"plasma/look-and-feel/{tema_global.ID}",
    *(f"plasma/plasmoids/{ident}" for ident in widgets.WIDGETS),
    f"plasma/wallpapers/{wallpaper.ID}",
    f"aurorae/themes/{janelas.NOME}",
    tema_global.ICONE_DO_MENU,
    tema_global.ICONE_DA_AREA,
    icones.TEMA,
    icones.LANCADOR,
    movimento.PACOTE,
    terminal.ESQUEMA,
    terminal.PERFIL,
    terminal.PROMPT,
    terminal.ORACOES,
    terminal.BIBLIA,
    str(Path(tema_global.WALLPAPER).parent),
    f"{sistema.FONTES}/GratiaSerif-*",
    f"{sistema.ESTILO}/styles/{estilo_dos_programas.ID}",
]


def main(argumentos: list[str]) -> None:
    destino = Path(argumentos[0]) if argumentos else PADRAO
    if argumentos:
        _exigir_so_nossos(destino)
    tons = paleta.carregar()
    _limpar(destino)
    esquema_de_cores.gerar(tons, destino / "color-schemes")
    estilo_do_plasma.gerar(tons, destino / "plasma")
    janelas.gerar(tons, destino)
    tema_global.gerar(tons, destino)
    wallpaper.gerar(tons, destino)
    widgets.gerar(tons, destino)
    terminal.gerar(tons, destino)
    icones.gerar(tons, destino)
    movimento.gerar(tons, destino)
    estilo_dos_programas.gerar(destino)
    # The font goes last because it needs packages you may not have. If it fails, at least
    # everything else is already done.
    try:
        fonte_do_relogio.gerar(fonte_do_relogio.localizar(), destino)
    except fonte_do_relogio.FonteAusente as erro:
        sys.exit(f"Erro: {erro}")


def _exigir_so_nossos(destino: Path) -> None:
    if destino.exists() and not destino.is_dir():
        sys.exit(f"Erro: {destino} não é uma pasta. Nada foi alterado.")
    alheios = [caminho for caminho in sorted(destino.rglob("*")) if not _nosso(
        caminho.relative_to(destino), e_pasta=caminho.is_dir() and not caminho.is_symlink())]
    if alheios:
        lista = "\n".join(f"  {caminho}" for caminho in alheios[:10])
        sys.exit(f"Erro: {destino} tem {len(alheios)} item(ns) que não são do tema:\n"
                 f"{lista}\nNada foi alterado. Escolha uma pasta vazia ou nova.")


def _nosso(rel: Path, e_pasta: bool) -> bool:
    """It's ours if it's in NOSSOS, inside one of them, or a folder on the way to one."""
    for nosso in map(Path, NOSSOS):
        n = len(nosso.parts)
        if len(rel.parts) >= n and Path(*rel.parts[:n]).full_match(nosso):
            return True
        if e_pasta and rel in nosso.parents:
            return True
    return False


def _limpar(destino: Path) -> None:
    """Cleans up the previous build, never following symlinks (who knows where they point)."""
    for nome in PASTAS:
        pasta = destino / nome
        if pasta.is_symlink():
            pasta.unlink()
        elif pasta.exists():
            shutil.rmtree(pasta)


if __name__ == "__main__":
    main(sys.argv[1:])
