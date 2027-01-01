"""The system's white line icons: which drawing answers to which name.

The drawings live in tema/icones_de_linha/desenhos.json, made by
arte/icones/desenhar_icones_de_linha.py. Every name also works with "-symbolic" at the end,
which is how Plasma usually asks for it.
"""

import json

from gratia import paleta

# Uses the color scheme of whoever asks; if nobody says anything, a bluish white.
MODELO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">
<style type="text/css" id="current-color-scheme">.ColorScheme-Text{{color:#{cor};}}</style>
<g class="ColorScheme-Text" fill="currentColor">
{corpo}</g>
</svg>
"""

# These I left to Breeze: kdeconnect, because it's an app; dialog-warning and data-warning,
# because the warning color matters; network-flightmode-off, because it has to look off.
APELIDOS = {
    "som0": "audio-volume-muted audio-off player-volume-muted",
    "som1": "audio-volume-low",
    "som2": "audio-volume-medium audio-volume-high audio-on audio-ready player-volume audio-speakers",
    "mic": "microphone microphone-sensitivity-low microphone-sensitivity-medium "
           "microphone-sensitivity-high audio-input-microphone",
    "mic-mudo": "microphone-sensitivity-muted",
    "rede0": "network-wireless-signal-none network-wireless-available network-wireless-disconnected",
    "rede1": "network-wireless-signal-weak network-wireless-acquiring",
    "rede2": "network-wireless-signal-ok network-wireless-signal-good",
    "rede3": "network-wireless-signal-excellent network-wireless network-wireless-on "
             "network-wireless-hotspot",
    "rede-fora": "network-wireless-off network-offline",
    "cabo": "network-wired network-wired-activated network-wired-available",
    "aviao": "network-flightmode-on",
    "escudo": "network-vpn security-high",
    "dente": "network-bluetooth network-wireless-bluetooth preferences-system-bluetooth",
    "dente-ligado": "network-bluetooth-activated preferences-system-bluetooth-activated",
    "dente-fora": "network-bluetooth-inactive preferences-system-bluetooth-inactive",
    "sino": "notifications notification-inactive notification-empty notification-progress-inactive",
    "sino-novo": "notification-active notification-progress-active",
    "sino-mudo": "notifications-disabled notification-disabled",
    "prancheta": "klipper edit-paste",
    "sol": "brightness-high brightness-low high-brightness low-brightness video-display-brightness "
           "redshift-status-day redshift-status-off",
    "lua": "system-suspend system-hibernate system-suspend-hibernate redshift-status-on",
    "desligar": "system-shutdown application-exit",
    "girar": "system-reboot view-refresh",
    "sair": "system-log-out",
    "cadeado": "system-lock-screen object-locked",
    "pessoa": "user-identity user im-user",
    "pessoas": "system-switch-user system-users",
    "lupa": "search edit-find system-search",
    "ajustes": "configure settings-configure",
    "alfinete": "window-pin pin",
    "menu": "application-menu open-menu",
    "fechar": "window-close dialog-close tab-close dialog-cancel edit-clear",
    "cima": "arrow-up go-up", "baixo": "arrow-down go-down",
    "volta": "go-previous arrow-left", "vai": "go-next arrow-right",
    "sobe": "go-parent-folder", "relogio": "go-jump-today document-open-recent view-history",
    "mais": "list-add", "menos": "list-remove", "certo": "dialog-ok dialog-ok-apply checkmark",
    "copiar": "edit-copy", "tesoura": "edit-cut", "lixeira": "edit-delete trash-empty",
    "lapis": "edit-rename document-edit",
    "casa": "go-home", "pasta-nova": "folder-new", "folha-nova": "document-new",
    "folha": "applications-office", "salvar": "document-save",
    "nota": "emblem-music view-media-track", "globo": "applications-internet applications-network network-workgroup "
                                             "folder-network folder-remote",
    "filme": "applications-multimedia", "imagem": "view-preview",
    "monitor": "video-display computer preferences-desktop-display-randr",
    "disco": "drive-harddisk drive-harddisk-root drive-harddisk-system drive-partition "
             "drive-removable-media drive-removable-media-usb drive-removable-media-usb-pendrive "
             "device-notifier media-flash", "estrela": "bookmarks favorite starred",
    "grade": "applications-all view-list-icons view-grid", "lista": "view-list-details view-list-text",
    "dividir": "view-split-left-right", "aba-nova": "tab-new",
    "codigo": "applications-development", "jogo": "applications-games",
    "paleta": "applications-graphics", "chip": "applications-system",
    "maleta": "applications-utilities applications-accessories",
    "frasco": "applications-science applications-education-science",
    "capelo": "applications-education", "bussola": "compass",
    "ajuda": "system-help help-about help-contents dialog-question",
    "info": "dialog-information data-information",
    "celular": "kdeconnect-tray smartphone", "cofre": "plasmavault",
    "impressora": "printer document-print", "nuvem": "weather-overcast weather-clouds",
    "camera": "camera-on camera-ready", "teclado": "input-keyboard",
    "tocar": "media-playback-start media-playback-playing", "pausar": "media-playback-pause "
    "media-playback-paused", "parar": "media-playback-stop media-playback-stopped",
    "pular": "media-skip-forward", "recuar": "media-skip-backward",
    "embaralhar": "media-playlist-shuffle", "repetir": "media-playlist-repeat media-repeat-all",
    "repetir-uma": "media-playlist-repeat-song media-repeat-single",
    "atualizar": "system-software-update update-none update-low update-medium update-high",
    "enviar": "document-send document-share",
}

# The sidebar of System Settings. Breeze draws these in every color there is.
NAS_CONFIGURACOES = {
    "ajustes": "preferences-desktop", "tecla": "preferences-desktop-keyboard-shortcut",
    "teclado": "preferences-desktop-keyboard input-keyboard-virtual",
    "rato": "preferences-desktop-mouse input-mouse", "touchpad": "preferences-desktop-touchpad input-touchpad",
    "toque": "preferences-desktop-touchscreen input-touchscreen preferences-desktop-gestures-touch",
    "bordas": "preferences-desktop-gestures-screenedges", "caneta": "preferences-desktop-tablet input-tablet",
    "jogo": "preferences-desktop-gaming input-gaming", "som3": "preferences-desktop-sound",
    "monitor": "preferences-desktop-display preferences-desktop-peripherals",
    "acesso": "preferences-desktop-accessibility", "disco": "preferences-system-disks",
    "impressora": "preferences-devices-printer", "camera": "camera-photo camera-web",
    "raio": "preferences-desktop-thunderbolt",
    "globo": "preferences-system-network preferences-system-network-connection "
             "preferences-web-browser-shortcuts",
    "nuvem-conta": "preferences-online-accounts", "tomada": "network-connect",
    "ponte": "preferences-system-network-proxy", "remoto": "preferences-system-network-remote",
    "imagem": "preferences-desktop-wallpaper", "pincel": "preferences-desktop-theme-global "
    "preferences-desktop-theme", "cores": "preferences-desktop-color",
    "janela": "preferences-desktop-theme-applications", "camadas": "preferences-desktop-plasma-theme",
    "moldura": "preferences-desktop-theme-windowdecorations", "grade": "preferences-desktop-icons",
    "ponteiro": "preferences-desktop-cursors", "letra": "preferences-desktop-font",
    "letras": "preferences-desktop-font-installer", "movimento": "preferences-desktop-animations",
    "brilhos": "preferences-desktop-effects", "abertura": "preferences-system-splash",
    "dia-noite": "lighttable", "janelas": "preferences-system-windows",
    "janela-certo": "preferences-system-windows-actions", "janela-x": "xorg",
    "alternar": "preferences-system-tabbox", "areas": "preferences-desktop-virtual",
    "atividades": "preferences-desktop-activities",
    "lupa": "preferences-desktop-baloo preferences-desktop-search plasma-search krunner",
    "sino": "preferences-desktop-notification-bell preferences-desktop-notification",
    "preferidos": "preferences-desktop-default-applications",
    "folha-vai": "preferences-desktop-filetype-association", "balao": "preferences-desktop-feedback",
    "bandeira": "preferences-desktop-locale", "relogio": "preferences-system-time",
    "pessoa": "preferences-desktop-user", "pessoas": "preferences-system-users",
    "cadeado": "preferences-desktop-user-password", "escudo": "preferences-security",
    "carteira": "kwalletmanager", "entrar": "preferences-system-login",
    "pilha8c": "preferences-system-power-management", "engrenagem": "preferences-system-session-services",
    "iniciar": "system-run", "pulso": "preferences-smart-status", "ortografia": "tools-check-spelling",
    "cd": "media-optical-audio media-optical", "filme": "preferences-desktop-multimedia",
    "info": "ktip", "codigo": "kdebugsettings",
}

# Only below 32 px. Above that, these names are the colorful folders.
LUGARES = {
    "casa": "user-home", "monitor": "user-desktop", "lixeira": "user-trash user-trash-full",
    "pasta": "folder inode-directory folder-open document-open-folder folder-open-recent", "folha": "folder-documents",
    "baixar": "folder-download folder-downloads", "nota": "folder-music",
    "imagem": "folder-pictures", "filme": "folder-videos", "lapis": "folder-templates",
    "pessoas": "folder-public folder-publicshare",
}


def _pilhas() -> dict[str, str]:
    """battery-NNN, plugged in or not, and with the power profiles."""
    nomes = {}
    for i in range(11):
        for tomada, sufixo in (("", ""), ("c", "-charging")):
            base = f"battery-{i * 10:03}{sufixo}"
            nomes[f"pilha{i}{tomada}"] = " ".join(
                [base, *(f"{base}-profile-{p}" for p in ("balanced", "performance", "powersave"))])
    nomes["pilha10"] += " battery battery-full"
    nomes["pilha10c"] += " battery-full-charging battery-full-charged"
    nomes["pilha1"] += " battery-low battery-caution"
    return nomes


def _redes() -> dict[str, str]:
    """network-wireless-NN and network-wireless-connected-NN, with a password or limited."""
    nomes = {f"rede{i}": [] for i in range(4)}
    for forca in (0, 20, 25, 40, 50, 60, 75, 80, 100):
        nivel = f"rede{0 if forca < 20 else 1 if forca < 45 else 2 if forca < 75 else 3}"
        base = f"network-wireless-{forca}"
        nomes[nivel] += [base, f"{base}-locked", f"{base}-limited",
                         f"network-wireless-connected-{forca:02}"]
    return {nivel: " ".join(lista) for nivel, lista in nomes.items()}


def nomes(tabela: dict[str, str]) -> dict[str, str]:
    """icon name -> drawing."""
    return {nome + fim: desenho for desenho, lista in tabela.items()
            for nome in lista.split() for fim in ("", "-symbolic")}


NOMES = (nomes(APELIDOS) | nomes(NAS_CONFIGURACOES) | nomes(_pilhas()) | nomes(_redes()))
NOMES_LUGARES = nomes(LUGARES)


def desenhos(tons: dict) -> dict[str, str]:
    """Every finished SVG, by drawing name."""
    arquivo = paleta.RAIZ / "tema" / "icones_de_linha" / "desenhos.json"
    corpos = json.loads(arquivo.read_text(encoding="utf-8"))
    return {nome: MODELO.format(cor=tons["icone_luz"], corpo=corpo)
            for nome, corpo in corpos.items()}
