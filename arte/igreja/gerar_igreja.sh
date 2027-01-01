#!/usr/bin/env bash
# Makes tema/igreja/igreja.webp out of original.webp. Needs gcc and ImageMagick.
set -euo pipefail

AQUI=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
T=$(mktemp -d)
trap 'rm -rf "${T:?}"' EXIT

gcc -O2 -Wall -Wextra "$AQUI/tratar_foto.c" -o "$T/tratar_foto" -lm
# ampliada.webp is original.webp four times bigger, made by ../dolorosa/ampliar.c and brought down
# to 3928x2210. In the photo the church's axis is a bit to the right, so from there a crop of
# 3840x2160+88+16 put it dead center.
magick "$AQUI/ampliada.webp" -depth 8 "$T/foto.ppm"
# The colors of a compressed photo come in blocks. Smooth the color, keep the detail.
magick "$T/foto.ppm" -colorspace YCbCr -channel GB -blur 0x10 +channel -colorspace sRGB \
    -depth 8 "$T/lisa.ppm"
magick "$T/lisa.ppm" -blur 0x12 -depth 8 "$T/borrada.ppm"
"$T/tratar_foto" "$T"/{lisa,borrada,tratada}.ppm
magick "$T/tratada.ppm" -quality 92 -define webp:method=6 "$AQUI/../../tema/igreja/igreja.webp"
