"""My own widgets: mini player, clock with calendar and app menu."""

import json
import shutil
from pathlib import Path

from gratia import desenhos_dos_icones, estilo_do_plasma, liturgia, paleta

PLAYER = "gratiaplena.player"
RELOGIO = "gratiaplena.relogio"
MENU = "gratiaplena.menu"
TEMA = paleta.RAIZ / "tema"

# id -> (folder in tema/, name, description, category, icon, files it takes from the others)
WIDGETS = {
    PLAYER: ("player", "Gratia Plena: mini player", "O que está tocando, com os controles",
             "Multimedia", "emblem-music-symbolic", ()),
    RELOGIO: ("relogio", "Gratia Plena: relógio", "Hora, data e calendário",
              "Date and Time", "preferences-system-time",
              ("wallpaper/contents/ui/horas_canonicas.js", "wallpaper/contents/ui/data_sem_ano.js",
               "wallpaper/contents/ui/RelogioDoSistema.qml", "liturgia/calendario.js",
               "player/sem_capa.webp", "player/grao.webp")),
    MENU: ("menu_apps", "Gratia Plena: menu", "Aplicativos, busca e sessão",
           "Application Launchers", "start-here-kde-symbolic",
           ("wallpaper/contents/ui/RelogioDoSistema.qml", "liturgia/calendario.js",
            "relogio/marianas.js")),
}
# This is what Plasma looks for to know what the Meta key opens.
OFERECE = {MENU: ["org.kde.plasma.launchermenu"]}
CORES = ("void", "obsidian", "noite", "imperial", "royal", "indicador", "celeste", "silver",
         "ouro", "sel_ouro",
         "prata_apagada", "icone_branco")


def gerar(tons: dict, destino: Path) -> list[Path]:
    """Writes the widgets to plasma/plasmoids in the destination and returns their folders."""
    cores = paleta.em_javascript(tons, CORES)
    pacotes = []
    for ident, (pasta, nome, descricao, categoria, icone, emprestados) in WIDGETS.items():
        pacote = destino / "plasma" / "plasmoids" / ident
        ui = pacote / "contents" / "ui"
        ui.mkdir(parents=True, exist_ok=True)
        servem = {".qml", ".js"} | ({".webp"} if ident == PLAYER else set())
        for arquivo in [a for a in (TEMA / pasta).iterdir() if a.suffix in servem]:
            shutil.copyfile(arquivo, ui / arquivo.name)
        for arquivo in emprestados:
            shutil.copyfile(TEMA / arquivo, ui / Path(arquivo).name)
        (ui / "cores.js").write_text(cores, encoding="utf-8")
        if ident == MENU:
            (pacote / "contents" / "images").mkdir(exist_ok=True)
            shutil.copyfile(TEMA / pasta / "oracoes.webp",
                            pacote / "contents" / "images" / "oracoes.webp")
            (ui / "anel.js").write_text(
                ".pragma library\n// Made by gerar.py from gratia/desenhos_dos_icones.py.\n" + "".join(
                    f"var {nome} = {valor};\n" for nome, valor in desenhos_dos_icones.ANEL.items()),
                encoding="utf-8")
        if ident in (RELOGIO, MENU):  # some feasts change with the country
            (ui / "pais.js").write_text(f".pragma library\nvar PAIS = {json.dumps(liturgia.pais())};\n",
                                        encoding="utf-8")
        if (TEMA / pasta / "config").is_dir():
            shutil.copytree(TEMA / pasta / "config", pacote / "contents" / "config", dirs_exist_ok=True)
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
