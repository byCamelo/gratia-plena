#!/usr/bin/env bash
# The two pictures of the player. Needs ImageMagick.
#   sem_capa.webp  the clouds and angels from the dome of the church, for songs without a cover
#   grao.webp      film grain, so the dark parts don't show bands
#
# Usage: bash arte/player/gerar_imagens.sh
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
DESTINO=$AQUI/../../tema/player
magick "$AQUI/../igreja/ampliada.webp" -crop 960x640+1440+60 +repage -resize 900x600! -quality 82 "$DESTINO/sem_capa.webp"
magick -size 256x256 -seed 7 xc:gray50 +noise Gaussian -colorspace Gray -level 20%,80% -quality 60 "$DESTINO/grao.webp"
