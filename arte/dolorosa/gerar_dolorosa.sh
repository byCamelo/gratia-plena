#!/usr/bin/env bash
# Makes everything in tema/dolorosa/ out of original.webp: the graded photo, the map of where
# the light may move and the compiled effect. Needs gcc, ImageMagick and qsb-qt6.
set -euo pipefail

AQUI=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
DESTINO="$AQUI/../../tema/dolorosa"
T=$(mktemp -d)
trap 'rm -rf "${T:?}"' EXIT

gcc -O2 -Wall -Wextra "$AQUI/tratar_foto.c" -o "$T/tratar_foto" -lm
magick "$AQUI/original.webp" -filter Lanczos -resize '1920x1080!' -unsharp 0x1.3+0.35+0.015 \
    -depth 8 "$T/foto.ppm"
magick "$T/foto.ppm" -blur 0x9 -depth 8 "$T/borrada.ppm"
magick "$AQUI/contorno_da_figura.png" -depth 8 "$T/figura.pgm"
magick "$AQUI/marca_fedora.png" -depth 8 "$T/fedora.pgm"
"$T/tratar_foto" "$T"/{foto,borrada}.ppm "$T"/{figura,fedora}.pgm "$T/tratada.ppm"
magick "$T/tratada.ppm" -quality 95 -define webp:method=6 "$DESTINO/dolorosa.webp"

# The map: in red, the figure and the Fedora logo, where the haze doesn't go; in green, how
# much light the haze has.
magick "$T/figura.pgm" -virtual-pixel edge -distort SRT '0,0 1 0 100,0' -blur 0x14 \
    -resize '480x270!' -fill white -draw 'circle 240,135 240,113' -blur 0x2 "$T/figura.png"
magick "$T/tratada.ppm" -colorspace gray -blur 0x40 -evaluate subtract 3% -evaluate multiply 7 \
    -resize '480x270!' "$T/penumbra.png"
magick "$T/figura.png" "$T/penumbra.png" \( "$T/figura.png" -evaluate set 0 \) -combine \
    -colorspace sRGB -define webp:lossless=true "$DESTINO/mapa.webp"

qsb-qt6 --qt6 -o "$DESTINO/luz.frag.qsb" "$DESTINO/luz.frag"
