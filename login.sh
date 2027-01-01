#!/usr/bin/env bash
# The login screen. It belongs to the whole system, so it's separate from install.sh and asks
# for your password (sudo).
#
#   ./login.sh          switches to SDDM with the Gratia Plena theme, from the next boot on
#   ./login.sh undo     goes back to the login screen you had
#
# Your session stays open the whole time. And if the new screen ever fails to start, the old
# one opens in its place.
set -euo pipefail
cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")"

RAIZ=${GRATIA_RAIZ:-} # only the tests set this
TEMA=$RAIZ/usr/share/sddm/themes/gratiaplena
CONFIG=$RAIZ/etc/sddm.conf.d/gratiaplena.conf
SOCORRO=$RAIZ/etc/systemd/system/sddm.service.d/gratiaplena.conf
VOLTAR=$RAIZ/usr/local/sbin/gratiaplena-undo-login
LIGACAO=$RAIZ/etc/systemd/system/display-manager.service

erro() { echo "Error: $*" >&2; exit 1; }

desfazer() {
    [[ -e $VOLTAR ]] || erro "the Gratia Plena login screen isn't installed. Nothing was changed."
    sudo "$VOLTAR"
}

instalar() {
    local antes
    python3 -m gratia.login
    [[ -f build-login/gratiaplena/Main.qml ]] || erro "the theme wasn't built. Nothing was changed."

    # Which login screen is in charge today? That's the one "undo" brings back.
    antes=$(basename "$(readlink "$LIGACAO" || true)")
    if [[ $antes == sddm.service && -e $VOLTAR ]]; then
        antes=$(sed -n 's/^ANTES=//p' "$VOLTAR") # just an update of ours
    fi
    [[ $antes =~ ^[a-z0-9@._-]+\.service$ ]] || erro "couldn't tell which login screen you use. Nothing was changed."

    # sddm-wayland-plasma opens the login with KWin, the same as the desktop.
    rpm -q sddm sddm-wayland-plasma >/dev/null 2>&1 || sudo dnf install sddm sddm-wayland-plasma
    rpm -q sddm sddm-wayland-plasma >/dev/null || erro "SDDM wasn't installed. Nothing was changed."

    # The way back goes in first.
    sudo install -d -m 755 "${VOLTAR%/*}" "${CONFIG%/*}" "${SOCORRO%/*}" "${TEMA%/*}"
    sudo tee "$VOLTAR" >/dev/null <<S
#!/usr/bin/env bash
# Goes back to the login screen from before Gratia Plena. Made by login.sh.
# Locked out? Press Ctrl+Alt+F3, log in there and run: sudo gratiaplena-undo-login
set -euo pipefail
ANTES=$antes
systemctl enable --force "\$ANTES"
rm -f "$CONFIG" "$SOCORRO"
rmdir --ignore-fail-on-non-empty "${SOCORRO%/*}"
rm -rf "$TEMA" "$VOLTAR"
systemctl daemon-reload
echo "Done. From the next boot on, the login screen is \${ANTES%.service} again."
S
    sudo chmod 755 "$VOLTAR"

    # Only our folder, and only files: a theme that runs as the login user has to be root's.
    sudo rm -rf "$TEMA.novo"
    sudo cp -r --no-preserve=mode,ownership build-login/gratiaplena "$TEMA.novo"
    sudo chmod -R u=rwX,go=rX "$TEMA.novo"
    sudo rm -rf "$TEMA"
    sudo mv "$TEMA.novo" "$TEMA"
    printf '# Made by login.sh. To undo: ./login.sh undo\n[Theme]\nCurrent=gratiaplena\nCursorTheme=breeze_cursors\n' |
        sudo tee "$CONFIG" >/dev/null
    if [[ $antes != sddm.service ]]; then
        printf '# Made by login.sh. If SDDM can'"'"'t start, the old login screen opens.\n[Unit]\nOnFailure=%s\n' "$antes" |
            sudo tee "$SOCORRO" >/dev/null
    fi
    if command -v restorecon >/dev/null; then
        sudo restorecon -R "$TEMA" "$CONFIG" "${SOCORRO%/*}" "$VOLTAR"
    fi

    # Only changes who opens on the next boot. Nothing running now is touched.
    sudo systemctl daemon-reload
    # It's a single swap, so there's never a moment without a login screen.
    sudo systemctl enable --force sddm.service

    cat <<S

Done. The new login screen shows up on the next boot.
  Take a look now:   sddm-greeter-qt6 --test-mode --theme $TEMA
  Go back:           ./login.sh undo
  Locked out?        Ctrl+Alt+F3, log in, and run: sudo gratiaplena-undo-login
S
}

case ${1:-} in
    '') instalar ;;
    undo) desfazer ;;
    *) erro "usage: ./login.sh [undo]" ;;
esac
