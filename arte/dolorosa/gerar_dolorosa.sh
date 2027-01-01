#!/usr/bin/env bash
# Makes everything in tema/dolorosa/ out of ampliada.webp: the graded photo, the map of where
# the light may move and the compiled effect. ampliada.webp is original.webp four times bigger,
# made by ampliar.c, and then brought down to 4K. Needs gcc, ImageMagick and qsb-qt6.
set -euo pipefail

AQUI=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
DESTINO="$AQUI/../../tema/dolorosa"
T=$(mktemp -d)
trap 'rm -rf "${T:?}"' EXIT

gcc -O2 -Wall -Wextra "$AQUI/tratar_foto.c" -o "$T/tratar_foto" -lm
magick "$AQUI/ampliada.webp" -depth 8 "$T/foto.ppm"
magick "$T/foto.ppm" -blur 0x18 -depth 8 "$T/borrada.ppm"
magick "$AQUI/contorno_da_figura.png" -resize '3840x2160!' -depth 8 "$T/figura.pgm"
magick "$AQUI/marca_fedora.png" -resize '3840x2160!' -depth 8 "$T/fedora.pgm"
"$T/tratar_foto" "$T"/{foto,borrada}.ppm "$T"/{figura,fedora}.pgm "$T/tratada.ppm"
magick "$T/tratada.ppm" -quality 95 -define webp:method=6 "$DESTINO/dolorosa.webp"

# The map: in red, the figure and the Fedora logo, where the haze doesn't go; in green, how
# much light the haze has.
magick "$T/figura.pgm" -virtual-pixel edge -distort SRT '0,0 1 0 200,0' -blur 0x28 \
    -resize '480x270!' -fill white -draw 'circle 240,135 240,113' -blur 0x2 "$T/figura.png"
magick "$T/tratada.ppm" -colorspace gray -blur 0x80 -evaluate subtract 3% -evaluate multiply 7 \
    -resize '480x270!' "$T/penumbra.png"
magick "$T/figura.png" "$T/penumbra.png" \( "$T/figura.png" -evaluate set 0 \) -combine \
    -colorspace sRGB -define webp:lossless=true "$DESTINO/mapa.webp"

qsb-qt6 --qt6 -o "$DESTINO/luz.frag.qsb" "$DESTINO/luz.frag"
