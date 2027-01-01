#!/usr/bin/env bash
# Builds the theme and applies it to your session. Want out? Run ./uninstall.sh
# or, if you no longer have this folder, ~/.local/share/gratiaplena/desinstalar.sh
set -euo pipefail
cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"
python3 gerar.py
exec python3 -m gratia.sistema instalar "$HOME"
