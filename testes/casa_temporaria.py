"""What several tests share: the project's root and a toy theme to install."""

import atexit
import functools
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent


def gerar_tema(destino, **opcoes):
    """Runs gerar.py. If only the font is missing, fine; any other failure fails the test."""
    processo = subprocess.run([sys.executable, "-B", str(RAIZ / "gerar.py"), str(destino)],
                              capture_output=True, text=True, **opcoes)
    sem_fonte = (processo.returncode == 1
                 and "A fonte Gratia Serif não foi gerada" in processo.stderr)
    if processo.returncode != 0 and not sem_fonte:
        raise AssertionError(f"gerar.py saiu com {processo.returncode}:\n"
                             f"{processo.stdout}{processo.stderr}")


@functools.cache
def tema_pequeno():
    """One build for all the installer tests, always the same one. Don't touch it!

    It comes from the real generators, with a tiny Breeze instead of the system's almost two
    thousand icons, and a wallpaper with every file but fake images. The
    font and Spotify are fake, so it doesn't matter what's installed.
    """
    import gerar
    from gratia import fonte_do_relogio, icones, icones_de_linha
    from testes.test_icones import LANCADOR_DO_SNAP, criar_breeze

    raiz = Path(tempfile.mkdtemp())
    atexit.register(shutil.rmtree, raiz)
    snap = raiz / "spotify.desktop"
    snap.write_text(LANCADOR_DO_SNAP, encoding="utf-8")
    miniatura = functools.partial(icones.gerar, spotify=snap,
                                  breeze=criar_breeze(raiz / "breeze"))
    build = raiz / "build"
    # A handful of line icons is enough: there are hundreds, all the same to the installer.
    poucos = dict(list(icones_de_linha.NOMES.items())[:6])
    with mock.patch.object(icones, "gerar", miniatura), \
            mock.patch.object(icones_de_linha, "NOMES", poucos), \
            mock.patch.object(icones_de_linha, "NOMES_LUGARES", poucos), \
            mock.patch.object(fonte_do_relogio, "localizar"), mock.patch.object(fonte_do_relogio, "gerar"):
        gerar.main([str(build)])
    for camada in build.glob("plasma/wallpapers/*/contents/images/*"):
        camada.write_text(camada.name)
    for rel, texto in {
        build / "fonts/GratiaSerif-SemiBold.otf": "fonte",
        build / "fonts/GratiaSerif-OFL.txt": "licença",
    }.items():
        rel.parent.mkdir(parents=True, exist_ok=True)
        rel.write_text(texto)
    return build
