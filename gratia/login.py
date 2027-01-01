"""The login screen: an SDDM theme, made from tema/login and the church of the lock screen.

It stays out of gerar.py and install.sh: those only deal with your home folder, and the login
screen belongs to the whole system. login.sh runs this file and takes it from there.
"""

import math
import shutil
import struct
import zlib
from pathlib import Path

from gratia import paleta, wallpaper

ID = "gratiaplena"
FONTE = paleta.RAIZ / "tema" / "login"
# The login user can't read your home folder, so everything it needs goes inside the theme.
DO_WALLPAPER = ("data_sem_ano.js", "horas_canonicas.js")
CORES = ("void", "obsidian", "marinho", "noite", "imperial", "aviso", "celeste", "silver",
         "rubi", "ouro")
LADO_DA_LUZ = 256
SAIDA = paleta.RAIZ / "build-login"


def gerar(tons: dict, destino: Path) -> Path:
    """Writes the theme to the destination, returns its folder."""
    pasta = destino / ID
    if pasta.exists():
        shutil.rmtree(pasta)
    shutil.copytree(FONTE, pasta, dirs_exist_ok=True)
    for nome in DO_WALLPAPER:
        shutil.copyfile(wallpaper.FONTE / "contents" / "ui" / nome, pasta / nome)
    shutil.copyfile(wallpaper.IGREJA, pasta / wallpaper.IGREJA.name)
    (pasta / "cores.js").write_text(paleta.em_javascript(tons, CORES), encoding="utf-8")
    (pasta / "luz.png").write_bytes(_luz(tons["celeste"]))
    return pasta


def _luz(cor: str) -> bytes:
    """A soft round glow as a PNG: full in the middle, nothing at the edge."""
    rgb = bytes.fromhex(cor)
    meio = (LADO_DA_LUZ - 1) / 2
    linhas = bytearray()
    for y in range(LADO_DA_LUZ):
        linhas.append(0)
        for x in range(LADO_DA_LUZ):
            longe = min(1.0, math.hypot(x - meio, y - meio) / meio)
            linhas += rgb + bytes([round(150 * (1 - longe) ** 2.4)])

    def parte(tipo: bytes, dados: bytes) -> bytes:
        return (struct.pack(">I", len(dados)) + tipo + dados
                + struct.pack(">I", zlib.crc32(tipo + dados)))

    return (b"\x89PNG\r\n\x1a\n"
            + parte(b"IHDR", struct.pack(">IIBBBBB", LADO_DA_LUZ, LADO_DA_LUZ, 8, 6, 0, 0, 0))
            + parte(b"IDAT", zlib.compress(bytes(linhas), 9)) + parte(b"IEND", b""))


if __name__ == "__main__":
    gerar(paleta.carregar(), SAIDA)
