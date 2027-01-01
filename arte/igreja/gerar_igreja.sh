#!/usr/bin/env bash
# Makes tema/igreja/igreja.webp out of original.webp. Needs gcc and ImageMagick.
set -euo pipefail

AQUI=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
T=$(mktemp -d)
trap 'rm -rf "${T:?}"' EXIT

gcc -O2 -Wall -Wextra "$AQUI/tratar_foto.c" -o "$T/tratar_foto" -lm
# In the photo the church's axis is a bit to the right. This crop puts it dead center.
magick "$AQUI/original.webp" -filter Lanczos -resize '1964x1105!' -unsharp 0x1.3+0.35+0.015 \
    -crop 1920x1080+44+8 +repage -depth 8 "$T/foto.ppm"
# The colors of a compressed photo come in blocks. Smooth the color, keep the detail.
magick "$T/foto.ppm" -colorspace YCbCr -channel GB -blur 0x5 +channel -colorspace sRGB \
    -depth 8 "$T/lisa.ppm"
magick "$T/lisa.ppm" -blur 0x6 -depth 8 "$T/borrada.ppm"
"$T/tratar_foto" "$T"/{lisa,borrada,tratada}.ppm
magick "$T/tratada.ppm" -quality 95 -define webp:method=6 "$AQUI/../../tema/igreja/igreja.webp"
