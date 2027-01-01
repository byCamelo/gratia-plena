"""My own widgets: mini player, clock with calendar and app menu."""

import json
import shutil
from pathlib import Path

from gratia import paleta, estilo_do_plasma

PLAYER = "gratiaplena.player"
RELOGIO = "gratiaplena.relogio"
MENU = "gratiaplena.menu"
TEMA = paleta.RAIZ / "tema"
DO_WALLPAPER = TEMA / "wallpaper" / "contents" / "ui"

# id -> (folder in tema/, name, description, category, icon, wallpaper files it uses)
WIDGETS = {
    PLAYER: ("player", "Gratia Plena: mini player", "O que está tocando, com os controles",
             "Multimedia", "emblem-music-symbolic", ()),
    RELOGIO: ("relogio", "Gratia Plena: relógio", "Hora, data e calendário",
              "Date and Time", "preferences-system-time",
              ("horas_canonicas.js", "data_sem_ano.js", "RelogioDoSistema.qml")),
    MENU: ("menu_apps", "Gratia Plena: menu", "Aplicativos, busca e sessão",
           "Application Launchers", "start-here-kde-symbolic", ()),
}
# This is what Plasma looks for to know what the Meta key opens.
OFERECE = {MENU: ["org.kde.plasma.launchermenu"]}
CORES = ("void", "obsidian", "noite", "imperial", "royal", "indicador", "celeste", "silver",
         "ouro", "icone_branco")
# The blackletter lives with the login screen, which can't borrow from anyone.
GOTICA = paleta.RAIZ / "tema" / "login"
IMAGENS = {
    MENU: (TEMA / "menu_apps" / "oracoes.png",),
    PLAYER: (GOTICA / "ManufacturingConsent.ttf", GOTICA / "ManufacturingConsent-OFL.txt"),
}


def gerar(tons: dict, destino: Path) -> list[Path]:
    """Writes the widgets to plasma/plasmoids in the destination and returns their folders."""
    cores = paleta.em_javascript(tons, CORES)
    pacotes = []
    for ident, (pasta, nome, descricao, categoria, icone, emprestados) in WIDGETS.items():
        pacote = destino / "plasma" / "plasmoids" / ident
        ui = pacote / "contents" / "ui"
        ui.mkdir(parents=True, exist_ok=True)
        for arquivo in [a for a in (TEMA / pasta).iterdir() if a.suffix in (".qml", ".js")]:
            shutil.copyfile(arquivo, ui / arquivo.name)
        for arquivo in emprestados:
            shutil.copyfile(DO_WALLPAPER / arquivo, ui / arquivo)
        (ui / "cores.js").write_text(cores, encoding="utf-8")
        for imagem in IMAGENS.get(ident, ()):
            (pacote / "contents" / "images").mkdir(exist_ok=True)
            shutil.copyfile(imagem, pacote / "contents" / "images" / imagem.name)
        opcoes = TEMA / pasta / "main.xml"
        if opcoes.exists():
            (pacote / "contents" / "config").mkdir(exist_ok=True)
            shutil.copyfile(opcoes, pacote / "contents" / "config" / "main.xml")
        (pacote / "metadata.json").write_text(json.dumps({
            "KPackageStructure": "Plasma/Applet",
            "KPlugin": {"Id": ident, "Name": nome, "Description": descricao,
                        "Category": categoria, "Icon": icone, "Version": estilo_do_plasma.VERSAO},
            "X-Plasma-API-Minimum-Version": "6.0",
            **({"X-Plasma-Provides": OFERECE[ident]} if ident in OFERECE else {}),
        }, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
        pacotes.append(pacote)
    return pacotes
