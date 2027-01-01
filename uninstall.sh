#!/usr/bin/env bash
# Puts everything back the way it was before the install and removes Gratia Plena.
# The installer leaves a copy of this file in ~/.local/share/gratiaplena/desinstalar.sh
set -euo pipefail
cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"
exec python3 -m gratia.sistema desinstalar "$HOME"
