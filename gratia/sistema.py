"""The heart of the installer: backs up, installs, updates and undoes everything.

The backup lives in <home>/.local/share/gratiaplena/backup/:
  arquivos/        copy of the items, with permissions and symlinks
  alvos/           contents of the files that were behind symlinks
  itens.json       what this backup covers (ARQUIVOS, at the time)
  alvos.json       target, sha256 and permissions of each linked file
  modos.json       type and permissions of each path
  manifesto.json   sha256 of each path (null: didn't exist); always written last

Folders go into the manifest along with everything inside them.

Right next to it:
  instalados.json                 the installed version, the files and folders it
                                  created and the values it wrote
  terminal.json                   how Konsole and bash were before (terminal.py)
  desinstalar.sh, gratia/         the uninstaller, which works without the project
  antes-de-desfazer-<date>/       the config replaced by a restore, in arquivos/
                                  and alvos/, just like the backup
  antes-de-atualizar-<date>/      what an update replaced (atualizar.py)

On uninstall, the backup becomes backup-YYYYMMDD-HHMMSS. Neither it nor the
antes-de-desfazer folders are ever deleted by this program. A backup that lost its
manifest becomes backup-incompleto-<date>.

Usage: python3 -m gratia.sistema instalar|desinstalar <home folder>
"""

import hashlib
import json
import os
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TextIO

from gratia import (estilo_do_plasma, estilo_dos_programas, icones, movimento, paleta, tema_global,
                    terminal)

ARQUIVOS: list[str] = [
    ".config/kdeglobals",
    ".config/kdedefaults",
    ".config/plasmarc",
    ".config/plasmashellrc",
    ".config/plasma-org.kde.plasma.desktop-appletsrc",
    ".config/kwinrc",
    ".config/kcminputrc",
    ".config/ksplashrc",
    ".config/kscreenlockerrc",
    ".config/gtk-3.0",
    ".config/gtk-4.0",
    ".config/gtkrc",
    ".config/gtkrc-2.0",
    ".config/xsettingsd",
    ".config/Trolltech.conf",
    ".config/auroraerc",
    ".config/breezerc",
    ".config/systemsettingsrc",
    ".gtkrc-2.0",
]

BUILD = paleta.RAIZ / "build"
# What goes from build/ to ~/.local/share. barra.js gets executed, not copied.
PASTAS_DO_TEMA = ["color-schemes", "plasma", "aurorae", "icons", "wallpapers", "kwin",
                  "konsole", "gratiaplena-terminal"]
# Goes along with them when this computer has Union, and that's not always.
ESTILO = "union"
FONTES = "fonts"
LANCADORES = "applications"  # only exists for people with the Snap version of Spotify

PAPEL = f"plasma/wallpapers/{estilo_do_plasma.ID}"
# CAREFUL with this file. If it exists and doesn't compile (cut short, or missing the ones
# it uses), the lock screen crashes and you're locked out. If it's just missing, the lock
# screen only loses its background. So it's the last one in and the first one out.
PRINCIPAL = f"{PAPEL}/contents/ui/main.qml"
BLOQUEIO = ".config/kscreenlockerrc"

# Without any of these, the desktop or the lock screen would have no background.
INDISPENSAVEIS = ["barra.js", f"{icones.TEMA}/index.theme",
                  f"{PAPEL}/metadata.json", PRINCIPAL,
                  f"{movimento.PACOTE}/metadata.json"]

VERSAO = 2  # the version this installer applies

# (file, groups, key, value): the lock screen uses our wallpaper, with its own clock instead
# of the original. I don't touch anything related to the password.
CONFIG_BLOQUEIO: list[tuple[str, list[str], str, str]] = [
    ("kscreenlockerrc", ["Greeter"], "WallpaperPlugin", estilo_do_plasma.ID),
    ("kscreenlockerrc", ["Greeter", "LnF", "General"], "alwaysShowClock", "false"),
    ("kscreenlockerrc", ["Greeter", "Wallpaper", estilo_do_plasma.ID, "General"],
     "Relogio", "true"),
]

# family -> Fedora packages that have the font
PACOTES = {
    "Inter": "rsms-inter-fonts",
    "JetBrains Mono": "jetbrains-mono-fonts",
    # this one is made by gerar.py, out of Cormorant Garamond
    "Gratia Serif": "catharsis-cormorant-garamond-fonts python3-fonttools",
}

PARAR_BARRA = ["systemctl", "--user", "stop", "plasma-plasmashell.service"]
LIGAR_BARRA = ["systemctl", "--user", "start", "plasma-plasmashell.service"]
REINICIAR_BARRA = ["systemctl", "--user", "restart", "plasma-plasmashell.service"]
# The service only takes three starts per minute. This resets the counter.
ZERAR_PARTIDAS = ["systemctl", "--user", "reset-failed", "plasma-plasmashell.service"]
# Answers "b true" while there's a plasmashell running, wherever it came from.
BARRA_VIVA = ["busctl", "--user", "call", "org.freedesktop.DBus",
              "/org/freedesktop/DBus", "org.freedesktop.DBus", "NameHasOwner", "s",
              "org.kde.plasmashell"]
# Some Plasma programs aren't in the PATH, like plasma-changeicons. Go figure.
PROGRAMAS_DO_PLASMA = "/usr/libexec"
CONSULTAS = 20
PAUSA = 0.5  # seconds between checks

RECARREGAR_KWIN = ["qdbus-qt6", "org.kde.KWin", "/KWin", "org.kde.KWin.reconfigure"]
AVISAR_CORES = ["dbus-send", "--session", "--type=signal", "/KGlobalSettings",
                "org.kde.KGlobalSettings.notifyChange", "int32:0", "int32:0"]
# Without this the menu icon only shows up in the next session, because Plasma doesn't look
# again at icon folders created after it started.
RELER_ICONES = ["dbus-send", "--session", "--type=signal", "/KIconLoader",
                "org.kde.KIconLoader.iconChanged", "int32:0"]

PROXIMA_SESSAO = ("Os programas abertos e os títulos das janelas só mudam por completo "
                  "depois de sair da sessão e entrar de novo.")

SINAIS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)

Executar = Callable[[list[str]], str]
Esperar = Callable[[float], None]


class Erro(Exception):
    """A problem I saw coming: you only get the message, not an ugly traceback."""


class SemBackup(Erro):
    """There's no complete backup to use."""


class BackupDanificado(Erro):
    """The backup exists, but doesn't match its own manifest."""


class LinkParaPasta(Erro):
    """There's a symlink to a folder, and the backup doesn't protect what's inside."""


class FaltaFonte(Erro):
    """The theme uses a font that isn't installed."""


class BuildIncompleto(Erro):
    """Nobody ran gerar.py yet."""


class ArquivoExistente(Erro):
    """Something else is already sitting where a theme file should go."""


class ComandoFalhou(Erro):
    """Some system tool didn't finish well."""


class RestauracaoIncompleta(Erro):
    """It was restored, but the config doesn't match the backup."""


class BarraAberta(Erro):
    """Can't be sure plasmashell really stopped."""


class CopiaFalhou(Erro):
    """Couldn't save the current config before restoring."""


class BarraNaoVoltou(Erro):
    """Everything worked, except plasmashell didn't come back."""


class Interrompido(KeyboardInterrupt):
    """Ctrl+C, closed terminal or someone asked us to stop."""

    def __init__(self, sinal: int):
        super().__init__(f"interrompido por {signal.Signals(sinal).name}")
        self.sinal = sinal


def fazer_backup(casa: Path) -> Path:
    """Saves the items in ARQUIVOS. A complete backup is never overwritten."""
    _recusar_link_para_pasta(casa, ARQUIVOS)
    backup = _pasta_backup(casa)
    if _tem_backup(casa):
        _ler_backup(backup)  # damaged: whoever called this can't go on
        return backup
    if backup.exists():  # interrupted, or just lost its manifest. No way to tell
        guardado = backup.rename(_nome_com_data(casa, "backup-incompleto"))
        _dizer(f"Havia um backup incompleto. Ele foi guardado em {guardado}")
    _copiar_estado(casa, ARQUIVOS, backup)
    return backup


def _recusar_link_para_pasta(casa: Path, itens: list[str]) -> None:
    for rel, modo in _retrato(casa, itens)[1].items():
        if modo == "link" and (casa / rel).is_dir():
            raise LinkParaPasta(
                f"{casa / rel} é um link para uma pasta, que o backup não protege. "
                "Troque o link por uma pasta comum e tente de novo.")


def _copiar_estado(casa: Path, itens: list[str], backup: Path) -> None:
    """Writes a copy of the items to backup, in the format described at the top of the file."""
    manifesto, modos = _retrato(casa, itens)
    copias = backup / "arquivos"
    copias.mkdir(parents=True)
    _copiar_itens(casa, itens, copias)

    alvos = _retrato_alvos(modos, casa)
    for rel, alvo in alvos.items():
        copia = backup / "alvos" / rel
        copia.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(casa / rel, copia)  # follows the symlink
        alvo["destino"] = os.path.realpath(casa / rel)

    if (_retrato(copias, itens) != (manifesto, modos)
            or _retrato_alvos(modos, backup / "alvos") != _sem_destino(alvos)):
        raise BackupDanificado("a configuração mudou enquanto era copiada. Nada foi "
                               "alterado: basta rodar de novo.")
    _gravar(backup / "itens.json", itens)
    _gravar(backup / "alvos.json", alvos)
    _gravar(backup / "modos.json", modos)
    _firmar(backup)  # before the manifest, since that's what vouches for all the rest
    _gravar(backup / "manifesto.json", manifesto)
    _firmar_pastas(backup.parents[1], ["/".join(backup.parts[-2:])])


def restaurar(casa: Path, backup: Path | None = None) -> None:
    """Puts the backed up items back the way they were. The backup stays."""
    backup = backup or _pasta_backup(casa)
    itens, _, _, alvos = _ler_backup(backup)  # checks everything before touching the home folder
    for rel in itens:
        atual, copia = casa / rel, backup / "arquivos" / rel
        if os.path.lexists(copia):
            _substituir(copia, atual)
        else:
            _tirar(atual)
    # last: a target may be inside an item we just copied
    for rel, alvo in alvos.items():
        _restaurar_alvo(backup / "alvos" / rel, alvo)


def conferir(casa: Path, backup: Path | None = None) -> list[str]:
    """The paths that differ from the backup. Empty list = all the same."""
    itens, manifesto, modos, alvos = _ler_backup(backup or _pasta_backup(casa))
    agora, modos_agora = _retrato(casa, itens)
    alvos, alvos_agora = _sem_destino(alvos), _retrato_alvos(modos_agora, casa)
    return sorted(
        rel for rel in manifesto.keys() | agora.keys()
        if (manifesto.get(rel), modos.get(rel), alvos.get(rel))
        != (agora.get(rel), modos_agora.get(rel), alvos_agora.get(rel)))


def instalar(casa: Path, build: Path, executar: Executar,
             esperar: Esperar = time.sleep) -> None:
    """Makes the backup, copies the theme and applies it. If anything fails, undoes it all.

    If the theme is already installed, it only brings what's new and respects what the user
    changed (see atualizar.py). Raises BarraNaoVoltou, without undoing anything, if only the
    final panel restart failed.
    """
    # Nothing changes until the backup is done, so a problem here just stops us.
    arquivos = _arquivos_do_tema(build)
    registro = _ler_registro(casa)
    if _instalado(registro):
        if not _tem_backup(casa):
            raise SemBackup(
                f"o tema está instalado, mas não há backup completo em "
                f"{_pasta_backup(casa)}. Nada foi alterado: um backup feito agora "
                "guardaria o próprio tema como se fosse a sua configuração antiga.")
        if not registro["incompleta"]:
            _novidades().atualizar(casa, build, arquivos, executar, esperar)
            return
    _exigir_fontes(arquivos, executar)
    arquivos, registro = _respeitar_lancador(casa, arquivos, registro)
    _exigir_caminhos_livres(casa, arquivos, registro)
    ja_havia = _tem_backup(casa)
    fazer_backup(casa)
    _dizer("Backup anterior mantido" if ja_havia else "Backup criado")

    aplicando = False
    with _sinais(_interromper):
        try:
            try:
                _copiar_desinstalador(casa)
                registro = _copiar_tema(casa, build, arquivos,
                                        {**registro, "incompleta": True, "papel": False})
                aplicando = True
                plano = _aplicar(casa, build, registro, executar, esperar)
                registro["somas"] = _somas(build, arquivos)
                _concluir_registro(casa, registro, plano.valores)
            finally:
                # Inside the outer try on purpose: a signal arriving right after another failure
                # also lands
                # in the except, and then nothing can interrupt the rollback.
                _ignorar_sinais()
        except BaseException as erro:
            _dizer("A instalação falhou. Restaurando a configuração anterior.",
                   sys.stderr)
            try:
                if aplicando or not _desfazer_copia(casa):
                    _desfazer(casa, executar, esperar, exigir_copia=False)
            except BarraNaoVoltou as falha:
                erro.add_note(str(falha))
            except BaseException as falha:
                motivo = str(falha) or type(falha).__name__
                erro.add_note("\n".join([f"A restauração também falhou: {motivo}",
                                         *getattr(falha, "__notes__", [])]))
            raise
        # The panel only sees new fonts after a restart. Signals are still ignored, so it doesn't
        # get stuck halfway.
        aviso = _ligar_barra(executar, REINICIAR_BARRA)
        _novidades().confirmar_papel(casa, plano)
    _dizer("Gratia Plena aplicado")
    _dizer(PROXIMA_SESSAO)
    _dizer(f"Para desfazer tudo, rode:\n  {_comando_desfazer(casa)}")
    if aviso:
        raise BarraNaoVoltou(aviso)


def desinstalar(casa: Path, executar: Executar, esperar: Esperar = time.sleep) -> None:
    """Restores the backup, checks it, removes the theme, gives back the terminal and archives
    the backup.

    Raises BarraNaoVoltou if all of that worked but the panel didn't open.
    """
    registro = _ler_registro(casa)
    # The old version gave the terminal back last, and sometimes stopped before getting there.
    so_o_terminal = not registro["arquivos"] and (casa / terminal.GUARDADO).exists()
    if (registro["sobras"] or so_o_terminal) and not _tem_backup(casa):
        _remover_sobras(casa)  # the config had already been restored
        return
    _ler_backup(_pasta_backup(casa))  # no intact backup, so don't even stop the panel
    _desfazer(casa, executar, esperar, exigir_copia=True)


def executar_comando(comando: list[str]) -> str:
    """Runs a real command and returns what it printed."""
    pastas = f"{os.environ.get('PATH', os.defpath)}{os.pathsep}{PROGRAMAS_DO_PLASMA}"
    try:
        fim = subprocess.run(comando, capture_output=True, text=True, timeout=120,
                             env={**os.environ, "PATH": pastas})
    except (OSError, subprocess.TimeoutExpired) as erro:
        raise ComandoFalhou(f"{comando[0]} não rodou: {erro}") from erro
    if fim.returncode:
        detalhe = (fim.stderr or fim.stdout).strip()
        raise ComandoFalhou(
            f"{' '.join(comando[:4])} terminou com código {fim.returncode}: {detalhe}")
    return fim.stdout


def main(argumentos: list[str], executar: Executar = executar_comando) -> int:
    try:
        match argumentos:
            case ["instalar", casa]:
                try:
                    instalar(Path(casa).absolute(), BUILD, executar)
                except BarraNaoVoltou:  # the rest is already installed
                    _ligar_terminal(Path(casa).absolute())
                    raise
                _ligar_terminal(Path(casa).absolute())
            case ["desinstalar", casa]:
                desinstalar(Path(casa).absolute(), executar)
            case _:
                _dizer("Uso: python3 -m gratia.sistema instalar|desinstalar "
                       "<pasta pessoal>", sys.stderr)
                return 2
    except (Erro, OSError, KeyboardInterrupt) as erro:
        interrompido = isinstance(erro, KeyboardInterrupt)
        mensagem = "Interrompido." if interrompido else f"Erro: {erro}"
        _dizer("\n".join([mensagem, *getattr(erro, "__notes__", [])]), sys.stderr)
        # 128 + signal number, just like the shell does
        return 128 + getattr(erro, "sinal", signal.SIGINT) if interrompido else 1
    return 0


def _ligar_terminal(casa: Path) -> None:
    if aviso := terminal.ligar(casa):
        _dizer(aviso, sys.stderr)


def _novidades():
    """atualizar imports this module, so I only import it when it's needed."""
    from gratia import atualizar
    return atualizar


def _arquivos_do_tema(build: Path) -> list[str]:
    """What's going to be installed, relative to build/ and to ~/.local/share."""
    for nome in [*PASTAS_DO_TEMA, *INDISPENSAVEIS]:
        if not (build / nome).exists():
            raise BuildIncompleto(f"falta {build / nome}. Rode python3 gerar.py antes.")
    return sorted(caminho.relative_to(build).as_posix()
                  for pasta in [*PASTAS_DO_TEMA, FONTES, LANCADORES, ESTILO]
                  for caminho in (build / pasta).rglob("*") if caminho.is_file())


def _exigir_fontes(arquivos: list[str], executar: Executar) -> None:
    familias = {nome.strip() for linha in executar(["fc-list", ":", "family"]).splitlines()
                for nome in linha.split(",")}
    # only the font file counts: the license starts with the same name
    if any(rel.startswith(f"{FONTES}/GratiaSerif-") and rel.endswith((".otf", ".ttf"))
           for rel in arquivos):
        familias.add("Gratia Serif")
    faltam = [nome for nome in PACOTES if nome not in familias]
    if faltam:
        pacotes = " ".join(PACOTES[nome] for nome in faltam)
        raise FaltaFonte(
            f"faltam fontes: {', '.join(faltam)}. Nada foi alterado. Instale com\n"
            f"  sudo dnf install {pacotes}\n"
            "e rode ./install.sh de novo.")


def _exigir_caminhos_livres(casa: Path, arquivos: list[str], registro: dict) -> None:
    """If the spot is taken by something that didn't come from us, I refuse."""
    dados, nossos = _pasta_dados(casa), set(registro["arquivos"])
    ocupados = []
    for rel in arquivos:
        alvo = dados / rel
        if os.path.lexists(alvo) and (rel not in nossos or alvo.is_dir()):
            ocupados.append(alvo)
        ocupados += [pai for pai in alvo.parents
                     if os.path.lexists(pai) and not pai.is_dir()]
    if ocupados:
        lista = "\n".join(f"  {caminho}" for caminho in dict.fromkeys(ocupados))
        raise ArquivoExistente(
            f"estes caminhos já existem e não são do Gratia Plena:\n{lista}\n"
            "Nada foi alterado. Mova-os para outro lugar e tente de novo.")


def _respeitar_lancador(casa: Path, arquivos: list[str],
                        registro: dict) -> tuple[list[str], dict]:
    """Drops Spotify's launcher from the lists if the one there belongs to the user."""
    rel = icones.LANCADOR
    if (rel not in arquivos or not os.path.lexists(_pasta_dados(casa) / rel)
            or _lancador_e_nosso(casa, registro)):
        return arquivos, registro
    _dizer("Mantive o seu lançador do Spotify, então o ícone dele não muda")
    return ([a for a in arquivos if a != rel],
            {**registro, "arquivos": [a for a in registro["arquivos"] if a != rel]})


def _lancador_e_nosso(casa: Path, registro: dict) -> bool:
    """It came from the install and nobody has touched it since."""
    if icones.LANCADOR not in registro["arquivos"]:
        return False
    if registro["incompleta"] or registro["atualizando"]:
        return True  # the copy may have stopped halfway
    alvo = _pasta_dados(casa) / icones.LANCADOR
    estado = None if alvo.is_symlink() else _estado(alvo)
    return bool(estado and registro["lancador"] in (None, estado["sha256"]))


def _copiar_desinstalador(casa: Path) -> None:
    """Leaves an uninstaller in the home folder that doesn't need the project.

    Swaps the whole code folder at once. Half of one version and half of another could break
    right when you need to undo things, and that would be the worst time.
    """
    guarda = _guarda(casa)
    novo = guarda / "gratia.novo"
    try:
        _apagar(novo)
        shutil.copytree(paleta.RAIZ / "gratia", novo,
                        ignore=shutil.ignore_patterns("__pycache__"))
        _substituir(novo, guarda / "gratia")
    finally:
        _apagar(novo)
    _substituir(paleta.RAIZ / "uninstall.sh", guarda / "desinstalar.sh")


def _remover_desinstalador(casa: Path) -> None:
    """It may even be running right now, no problem: the code is already in memory."""
    for nome in ("desinstalar.sh", "gratia.novo", "gratia"):
        _tirar(_guarda(casa) / nome)


def _comando_desfazer(casa: Path) -> str:
    """The command to undo everything, with the full path."""
    instalado = _guarda(casa) / "desinstalar.sh"
    script = instalado if instalado.is_file() else paleta.RAIZ / "uninstall.sh"
    return shlex.quote(str(script))


def _copiar_tema(casa: Path, build: Path, arquivos: list[str], registro: dict) -> dict:
    """Copies the files and returns the record, already saved.

    Each one shows up whole or not at all. If any belongs to the wallpaper, the list also needs
    PRINCIPAL, which leaves before all of them and comes back last.
    """
    dados = _pasta_dados(casa)
    pastas = {pai.as_posix() for rel in arquivos for pai in list(Path(rel).parents)[:-1]
              if not (dados / pai).exists()}
    # Written before copying. If it stops halfway, we know what to remove.
    registro = {**registro, "sobras": False,
                "arquivos": sorted({*registro["arquivos"], *arquivos}),
                "pastas": sorted({*registro["pastas"], *pastas})}
    if icones.LANCADOR in arquivos:
        registro["lancador"] = _estado(build / icones.LANCADOR)["sha256"]
    _gravar(_caminho_registro(casa), registro)
    for rel in sorted(arquivos, key=_ordem_de_chegada):
        if _do_papel(rel):
            _tirar_principal(dados)
        alvo = dados / rel
        alvo.parent.mkdir(parents=True, exist_ok=True)
        novo = _provisorio(alvo)
        try:
            _apagar(novo)
            shutil.copyfile(build / rel, novo)
            if rel == PRINCIPAL:
                _firmar(dados / PAPEL)
            _por_no_lugar(novo, alvo)
        except BaseException:
            _apagar(novo)
            raise
    _firmar_pastas(dados, arquivos)
    return registro


def _somas(build: Path, arquivos: list[str]) -> dict[str, str]:
    """So when one of them leaves the theme, I can tell if it's still the one I installed."""
    return {rel: _estado(build / rel)["sha256"] for rel in arquivos}


def _do_papel(rel: str) -> bool:
    return rel.startswith(f"{PAPEL}/")


def _ordem_de_chegada(rel: str) -> tuple[bool, bool]:
    return _do_papel(rel), rel == PRINCIPAL


def _tirar_principal(dados: Path) -> None:
    """Before touching the wallpaper package: without PRINCIPAL, the lock screen ignores it."""
    principal = dados / PRINCIPAL
    if _arquivo_ou_link(principal):
        principal.unlink()
        _sincronizar(principal.parent)


def _provisorio(alvo: Path) -> Path:
    """Where a file gets written before it earns its real name."""
    return alvo.with_name(f".{alvo.name}.gratiaplena-novo")


def _de_lado(alvo: Path) -> Path:
    """Where a folder waits while the new one takes its place."""
    return alvo.with_name(f".{alvo.name}.gratiaplena-velho")


def _por_no_lugar(novo: Path, alvo: Path) -> None:
    """Swaps alvo for novo in one go, with the contents already on disk."""
    if not novo.is_symlink():
        _sincronizar(novo)
    os.replace(novo, alvo)


# btrfs can write one change to disk and lose another that came before. So everything the
# rollback depends on goes to disk before the next step: the copy, then the record, then the
# theme. Paranoid? Yes. But it's someone's lock screen.


def _firmar(caminho: Path) -> None:
    """Makes sure a file is on disk, or a folder with everything in it."""
    itens = [caminho, *caminho.rglob("*")] if _pasta_real(caminho) else [caminho]
    for item in reversed(itens):  # folders go after what's inside them
        if not item.is_symlink() and (item.is_file() or item.is_dir()):
            try:
                _sincronizar(item)
            except FileNotFoundError:
                pass  # some running program just replaced it


def _firmar_pastas(base: Path, rels: list[str]) -> None:
    """Makes sure these items' arrival (or departure) is on disk: the folders, up to base."""
    for pasta in {base / pai for rel in rels for pai in Path(rel).parents}:
        if _pasta_real(pasta):
            _sincronizar(pasta)


def _firmar_config(casa: Path) -> None:
    for rel in ARQUIVOS:
        _firmar(casa / rel)
    _firmar_pastas(casa, ARQUIVOS)


def _sincronizar(caminho: Path) -> None:
    descritor = os.open(caminho, os.O_RDONLY)
    try:
        os.fsync(descritor)
    finally:
        os.close(descritor)


def _concluir_registro(casa: Path, registro: dict, valores: dict) -> None:
    """Only from here on does the theme count as really installed."""
    _firmar_config(casa)
    _gravar(_caminho_registro(casa), {
        **registro, "versao": VERSAO, "incompleta": False, "atualizando": None,
        "valores": valores})


def _aplicar(casa: Path, build: Path, registro: dict, executar: Executar,
             esperar: Esperar):
    """Applies the whole theme and returns the Plan of what atualizar.py added."""
    executar(["plasma-apply-lookandfeel", "-a", tema_global.ID])
    _repor_abertura(casa)
    executar(["plasma-apply-colorscheme", tema_global.ESQUEMA])
    executar(["plasma-apply-desktoptheme", tema_global.ID])
    for arquivo, grupo, chave, valor in _ajustes():
        executar(["kwriteconfig6", "--file", arquivo, "--group", grupo,
                  "--key", chave, valor])
    executar(RECARREGAR_KWIN)
    executar(RELER_ICONES)
    saida = executar(["qdbus-qt6", "org.kde.plasmashell", "/PlasmaShell",
                      "org.kde.PlasmaShell.evaluateScript",
                      (build / "barra.js").read_text(encoding="utf-8")])
    if "SEM_BARRA" in saida:
        _dizer("Aviso: não achei uma barra inferior, então a barra ficou como estava.",
               sys.stderr)
    executar(["plasma-apply-wallpaperimage", str(_pasta_dados(casa) / tema_global.WALLPAPER)])
    plano = _novidades().planejar(casa, registro, novo=True)
    _novidades().aplicar(plano, executar, esperar)
    return plano


def _repor_abertura(casa: Path) -> None:
    """Gives back the user's splash screen, which the global theme replaces without asking."""
    _restaurar_so(casa, _pasta_backup(casa),
                  ".config/ksplashrc", ".config/kdedefaults/ksplashrc")


def _restaurar_so(casa: Path, backup: Path, *rels: str) -> None:
    """Same as restaurar, but only for these files."""
    alvos = _ler_backup(backup)[3]
    for rel in rels:
        copia = backup / "arquivos" / rel
        if os.path.lexists(copia):
            _substituir(copia, casa / rel)
        else:
            _tirar(casa / rel)
        if rel in alvos:
            _restaurar_alvo(backup / "alvos" / rel, alvos[rel])


def _ajustes() -> list[tuple[str, str, str, str]]:
    """(file, group, key, value) for what the global theme doesn't set by itself."""
    def fonte(familia: str, tamanho: int = 10, peso: int = 400) -> str:
        return f"{familia},{tamanho},-1,5,{peso},0,0,0,0,0,0,0,0,0,0,1"

    janela = {**tema_global.DECORACAO, "ButtonsOnLeft": "", "ButtonsOnRight": "IAX"}
    fontes = {
        "font": fonte("Inter"),
        "menuFont": fonte("Inter"),
        "toolBarFont": fonte("Inter"),
        "smallestReadableFont": fonte("Inter", tamanho=8),
        "fixed": fonte("JetBrains Mono"),
    }
    return [
        *(("kwinrc", "org.kde.kdecoration2", c, v) for c, v in janela.items()),
        *(("kdeglobals", "General", c, v) for c, v in fontes.items()),
        ("kdeglobals", "WM", "activeFont", fonte("Inter", peso=500)),
    ]


def _desfazer_copia(casa: Path) -> bool:
    """Removes the copied theme, if the config is still the one in the backup.

    Nothing was applied, so there's no need to stop the panel or rewrite the config. Returns
    False, without changing anything, if the config is a different one.
    """
    with _restauracao(casa):
        if conferir(casa):
            return False
        _dizer("Configuração idêntica ao backup")
        sobras = _remover_tema(casa)
        _encerrar(casa, sobras)
        _avisar_sobras(casa, sobras)
        return True


def _desfazer(casa: Path, executar: Executar, esperar: Esperar,
              exigir_copia: bool) -> None:
    """Goes back to the backup. If it stops halfway, just run it again.

    Saves the current state first. If that fails, exigir_copia decides: stop everything, or go
    on with a warning. Raises BarraNaoVoltou if only the panel failed.
    """
    guardado = aviso = None
    tem_efeito = f"{movimento.PACOTE}/metadata.json" in _ler_registro(casa)["arquivos"]
    try:
        with _restauracao(casa):
            try:
                _parar_barra(executar, esperar)
                guardado = _guardar_ou_avisar(casa, exigir_copia)
                _marcar_incompleta(casa)
                # Before restoring, to free some space if the disk is full. Only the lock screen
                # goes back
                # in between, since it can't keep pointing to a package that's leaving.
                sobras = _remover_tema(casa, antes_do_papel=lambda: _restaurar_so(
                    casa, _pasta_backup(casa), BLOQUEIO))
                _soltar_estilo(casa, executar)
                restaurar(casa)
                diferentes = conferir(casa)
            finally:
                aviso = _ligar_barra(executar, LIGAR_BARRA)
            if diferentes:
                raise RestauracaoIncompleta("a configuração restaurada difere do "
                                            "backup em: " + ", ".join(diferentes))
            _dizer("Configuração idêntica ao backup")
            if guardado:
                _dizer("As mudanças feitas desde a instalação foram desfeitas. "
                       f"A configuração como estava ficou em {guardado}")

            # No plasma-apply-* here: they'd write all over what was just restored.
            for comando in (RECARREGAR_KWIN, AVISAR_CORES, RELER_ICONES):
                _tentar(executar, comando, "alguns programas só mudam na próxima sessão")
            if tem_efeito:
                _novidades().repor_efeitos(casa, executar)
            _encerrar(casa, sobras)
            _dizer(PROXIMA_SESSAO)
            _avisar_sobras(casa, sobras)
    except BaseException as erro:
        if guardado:
            erro.add_note(f"A configuração de antes desta tentativa está em {guardado}")
        if aviso:
            erro.add_note(aviso)
        raise
    if aviso:
        raise BarraNaoVoltou(aviso)


def _soltar_estilo(casa: Path, executar: Executar) -> None:
    """Backups from before the Union style don't have systemsettingsrc, so restoring them won't
    take our two lines out. Without this, Settings would keep asking for a style that's gone.
    """
    itens, *_ = _ler_backup(_pasta_backup(casa))
    valores = _ler_registro(casa)["valores"]
    for arquivo, grupos, chave, valor in estilo_dos_programas.CONFIG:
        if (f".config/{arquivo}" not in itens
                and valores.get(f"{arquivo} [{']['.join(grupos)}] {chave}") == valor):
            _tentar(executar, ["kwriteconfig6", "--file", arquivo,
                               *(p for g in grupos for p in ("--group", g)),
                               "--key", chave, "--delete"],
                    "as Configurações do sistema podem continuar pedindo o estilo do tema")


def _marcar_incompleta(casa: Path) -> None:
    """From here on the theme is no longer fully installed.

    If the rollback stops halfway, a new install applies everything again, instead of mistaking
    what already went back for the user's choices.
    """
    registro = _ler_registro(casa)
    if registro["incompleta"]:
        return
    if not _lancador_e_nosso(casa, registro):  # the user edited it, so it stays
        registro["arquivos"] = [a for a in registro["arquivos"] if a != icones.LANCADOR]
    _gravar(_caminho_registro(casa), {**registro, "incompleta": True})


def _guardar_ou_avisar(casa: Path, exigir_copia: bool) -> Path | None:
    try:
        return _guardar_estado(casa)
    except (OSError, Erro) as erro:
        motivo = f"não consegui guardar a configuração atual antes de restaurar: {erro}"
        if exigir_copia:
            raise CopiaFalhou(f"{motivo}\nNada foi restaurado.") from erro
        _dizer(f"Aviso: {motivo}\nMudanças feitas depois da instalação podem se perder.",
               sys.stderr)
        return None


def _guardar_estado(casa: Path) -> Path | None:
    """Copies everything the restore is about to replace. None: already matches the backup."""
    if not conferir(casa):
        return None
    itens, _, _, alvos = _ler_backup(_pasta_backup(casa))
    pasta = _nome_com_data(casa, "antes-de-desfazer")
    parcial = _parcial(pasta)
    parcial.mkdir(mode=0o700)
    try:
        copias = parcial / "arquivos"
        copias.mkdir()
        _copiar_itens(casa, itens, copias)
        if _retrato(copias, itens) != _retrato(casa, itens):
            raise CopiaFalhou("a cópia não confere com os arquivos originais")
        # The restore also writes to the files that were behind symlinks.
        for rel, alvo in alvos.items():
            destino = Path(alvo["destino"])
            if os.path.lexists(destino) and not _pasta_real(destino):
                copia = parcial / "alvos" / rel
                copia.parent.mkdir(parents=True, exist_ok=True)
                _copiar(destino, copia)
        return _publicar(parcial, pasta)
    except BaseException:
        _apagar(parcial)
        raise


@contextmanager
def _restauracao(casa: Path) -> Iterator[None]:
    """Keeps interruptions out. If it fails, the error tells you how to try again."""
    with _sinais(signal.SIG_IGN):
        try:
            yield
        except BaseException as erro:
            erro.add_note(f"O backup continua em {_pasta_backup(casa)}\n"
                          f"Para restaurar, rode:\n  {_comando_desfazer(casa)}")
            raise


def _parar_barra(executar: Executar, esperar: Esperar) -> None:
    """Stops plasmashell, and only returns once it's really gone.

    It rewrites its own config on exit: one that stayed open would undo the whole restore.
    systemctl only speaks for the service, and plasmashell may have been started some other
    way, hence the check.
    """
    executar(PARAR_BARRA)
    for tentativa in range(CONSULTAS):
        if tentativa:
            esperar(PAUSA)
        try:
            resposta = executar(BARRA_VIVA).strip()
        except Exception as erro:
            raise BarraAberta(
                f"não consegui confirmar que o plasmashell parou: {erro}") from erro
        if resposta == "b false":
            return
        if resposta != "b true":
            raise BarraAberta("não consegui confirmar que o plasmashell parou: "
                              f"resposta inesperada {resposta!r}")
    raise BarraAberta("o plasmashell continua aberto, fora do serviço do sistema. "
                      "Feche-o com: kquitapp6 plasmashell")


def _ligar_barra(executar: Executar, comando: list[str]) -> str | None:
    """Opens the panel, with a second chance. Returns the warning if it doesn't work."""
    for _ in range(2):
        try:
            executar(ZERAR_PARTIDAS)
        except Exception:
            pass  # just helps; the next command is the one that matters
        try:
            executar(comando)
            return None
        except Exception as erro:
            motivo = erro
    return (f"a barra não voltou ({motivo}). Para tentar à mão, rode:\n"
            f"  {' '.join(ZERAR_PARTIDAS)}\n  {' '.join(comando)}")


def _encerrar(casa: Path, sobras: dict[str, list[str]]) -> None:
    """Wraps it all up: backup archived and, if nothing is left, everything of ours is gone."""
    terminal.desligar(casa)  # before the record: if it stops here, it can all be run again
    _guardar_sobras(casa, sobras)
    _dizer(f"Backup guardado em {_arquivar_backup(casa)}")
    _concluir_remocao(casa, sobras)


def _remover_sobras(casa: Path) -> None:
    """Has another go at what an earlier removal couldn't do."""
    with _sinais(signal.SIG_IGN):
        terminal.desligar(casa)
        sobras = _remover_tema(casa)
        _guardar_sobras(casa, sobras)
        _concluir_remocao(casa, sobras)
        if not _ha(sobras):
            _dizer("O que restava do tema foi removido")
        _avisar_sobras(casa, sobras)


def _ha(sobras: dict[str, list[str]]) -> bool:
    return any(sobras.values())


def _guardar_sobras(casa: Path, sobras: dict[str, list[str]]) -> None:
    """The record keeps only what's left. Nothing left? Then it goes too."""
    if _ha(sobras):
        _gravar(_caminho_registro(casa), {**sobras, "sobras": True})
    else:
        _caminho_registro(casa).unlink(missing_ok=True)
        # Before the backup moves away: a record without a backup would block everything.
        _sincronizar(_guarda(casa))


def _concluir_remocao(casa: Path, sobras: dict[str, list[str]]) -> None:
    """The uninstaller is the last one out, and only when there's nothing left to remove."""
    if _ha(sobras):
        return
    try:
        _remover_desinstalador(casa)
    except OSError as erro:
        _dizer(f"Aviso: o desinstalador não pôde ser apagado: {erro}", sys.stderr)


def _avisar_sobras(casa: Path, sobras: dict[str, list[str]]) -> None:
    if _ha(sobras):
        lista = "\n".join(f"  {_pasta_dados(casa) / rel}"
                          for rel in sobras["arquivos"] + sobras["pastas"])
        _dizer("Aviso: a configuração foi restaurada, mas isto não pôde ser apagado:\n"
               f"{lista}\nDepois de resolver a permissão, rode de novo:\n"
               f"  {_comando_desfazer(casa)}", sys.stderr)


def _tentar(executar: Executar, comando: list[str], consequencia: str) -> None:
    """Runs a command that isn't allowed to get in the way of the rest of the restore."""
    try:
        executar(comando)
    except Exception as erro:
        _dizer(f"Aviso: {consequencia} ({erro}). Para tentar à mão, rode:\n"
               f"  {' '.join(comando)}", sys.stderr)


def _dizer(texto: str, fluxo: TextIO | None = None) -> None:
    """A print that never blows up. Nobody listening is no reason to stop."""
    fluxo = fluxo or sys.stdout
    try:
        print(texto, file=fluxo, flush=True)
    except BrokenPipeError:
        try:  # otherwise Python tries again on exit and changes the exit code
            nulo = os.open(os.devnull, os.O_WRONLY)
            os.dup2(nulo, fluxo.fileno())
            os.close(nulo)
        except (OSError, ValueError):
            pass  # a stream without a descriptor
    except (OSError, ValueError):
        pass  # closed terminal, full disk


@contextmanager
def _sinais(tratador) -> Iterator[None]:
    """Changes who handles SINAIS and puts the old handlers back on the way out.

    A signal that was already ignored (nohup) stays ignored.
    """
    anteriores = {sinal: signal.getsignal(sinal) for sinal in SINAIS}
    try:
        for sinal, anterior in anteriores.items():
            if anterior != signal.SIG_IGN:
                signal.signal(sinal, tratador)
        yield
    finally:
        for sinal, anterior in anteriores.items():
            signal.signal(sinal, anterior)


def _ignorar_sinais() -> None:
    for sinal in SINAIS:
        signal.signal(sinal, signal.SIG_IGN)


def _interromper(sinal: int, _) -> None:
    _ignorar_sinais()  # the restore coming up next can't stop
    raise Interrompido(sinal)


def _remover_tema(casa: Path, menos: dict | None = None,
                  antes_do_papel: Callable[[], None] | None = None,
                  ) -> dict[str, list[str]]:
    """Removes the installed files and the folders we created that ended up empty.

    With menos (an earlier record), only removes what wasn't in it. If that takes something
    from the wallpaper, PRINCIPAL goes too, and the caller puts it back. antes_do_papel runs
    when only the wallpaper package is left.

    Returns what wouldn't leave, in the record's format. A wrong permission can't stop the
    config from being restored.
    """
    dados, registro = _pasta_dados(casa), _ler_registro(casa)
    for rel in registro["arquivos"]:
        try:  # copies a power cut left half done
            _provisorio(dados / rel).unlink(missing_ok=True)
        except OSError:
            pass  # if the copy won't go, neither will the file, and that one warns
    if menos:
        registro |= {nome: sorted(set(registro[nome]) - set(menos[nome]))
                     for nome in ("arquivos", "pastas")}
    arquivos, pastas = [], []

    def remover(rels: list[str]) -> None:
        for rel in rels:
            try:
                if _arquivo_ou_link(dados / rel):  # a folder here isn't ours
                    (dados / rel).unlink()
            except OSError:
                arquivos.append(rel)

    remover([rel for rel in registro["arquivos"] if not _do_papel(rel)])
    papel = [rel for rel in registro["arquivos"] if _do_papel(rel)]
    if papel:
        if antes_do_papel:
            antes_do_papel()
        try:
            _tirar_principal(dados)
        except OSError:
            arquivos += papel  # with this one in place, the others have to stay
        else:
            remover(papel)
    for rel in sorted(registro["pastas"], reverse=True):  # inside out
        pasta = dados / rel
        try:
            if _pasta_real(pasta) and not any(pasta.iterdir()):
                pasta.rmdir()
        except OSError:
            pastas.append(rel)
    try:
        _firmar_pastas(dados, registro["arquivos"] + registro["pastas"])
    except PermissionError:
        pass  # a locked folder: what stayed in it is already in the leftovers
    # the folders around a leftover go with it, next time
    pais = {pai.as_posix() for rel in arquivos + pastas for pai in Path(rel).parents}
    pastas += [rel for rel in registro["pastas"] if rel in pais and rel not in pastas]
    return {"arquivos": arquivos, "pastas": sorted(pastas)}


def _arquivo_ou_link(caminho: Path) -> bool:
    """Like is_file, but complains if it isn't allowed to look."""
    try:
        modo = caminho.lstat().st_mode
    except (FileNotFoundError, NotADirectoryError):
        return False
    return stat.S_ISREG(modo) or stat.S_ISLNK(modo)


def _arquivar_backup(casa: Path) -> Path:
    """Moves the backup out of the way, so the next install makes a new one."""
    return _pasta_backup(casa).rename(_nome_com_data(casa, "backup"))


def _parcial(pasta: Path) -> Path:
    """Where a dated folder is put together before getting its name."""
    return pasta.with_name(f"{pasta.name}.incompleta")


def _publicar(parcial: Path, pasta: Path) -> Path:
    """Gives the final name to a folder that's already whole on disk."""
    _firmar(parcial)
    parcial.rename(pasta)
    _sincronizar(pasta.parent)
    return pasta


def _nome_com_data(casa: Path, prefixo: str) -> Path:
    """A <prefix>-YYYYMMDD-HHMMSS path that doesn't exist yet."""
    while True:
        caminho = _guarda(casa) / time.strftime(f"{prefixo}-%Y%m%d-%H%M%S")
        if not caminho.exists() and not _parcial(caminho).exists():
            return caminho
        time.sleep(0.1)  # another one in the same second? Never overwrite


def _instalado(registro: dict) -> bool:
    return bool(registro["arquivos"]) and not registro["sobras"]


def _ler_registro(casa: Path) -> dict:
    return _ler_registro_em(_caminho_registro(casa))


def _ler_registro_em(caminho: Path) -> dict:
    """Reads the install record. The first version's only has the first two keys.

    arquivos, pastas  what the install created in ~/.local/share
    sobras            the config is back, only some files are left to delete
    versao            the installed version
    incompleta        a fresh install, or a removal, that never got to the end
    papel             the wallpaper was swapped and saved, or the user has another one
    valores           what we wrote to each key; null: the user picked it
    lancador          sha256 of the Spotify launcher we copied
    somas             sha256 of each file; the first versions didn't write it down
    atualizando       the antes-de-atualizar folder of an update that neither
                      finished nor managed to roll back
    """
    if not caminho.exists():
        return {"arquivos": [], "pastas": [], "sobras": False, "versao": 0,
                "incompleta": False, "papel": False, "valores": {}, "lancador": None,
                "somas": {}, "atualizando": None}
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        registro = {nome: dados[nome] for nome in ("arquivos", "pastas")}
        if not all(isinstance(rel, str) for rels in registro.values() for rel in rels):
            raise ValueError("caminho inválido")
        for nome in ("sobras", "incompleta", "papel"):
            registro[nome] = dados.get(nome) is True
        registro["versao"] = int(dados.get("versao", 1))
        for nome in ("valores", "somas"):
            registro[nome] = dict(dados.get(nome, {}))
        for nome in ("lancador", "atualizando"):
            registro[nome] = dados.get(nome)
            if not isinstance(registro[nome], str | None):
                raise ValueError(f"{nome} inválido")
    except (OSError, ValueError, LookupError, TypeError) as erro:
        raise BackupDanificado(
            f"a lista de arquivos instalados em {caminho} está ilegível: {erro}") from erro
    return registro


def _pasta_dados(casa: Path) -> Path:
    return casa / ".local/share"


def _guarda(casa: Path) -> Path:
    return casa / ".local/share/gratiaplena"


def _caminho_registro(casa: Path) -> Path:
    return _guarda(casa) / "instalados.json"


def _pasta_backup(casa: Path) -> Path:
    return _guarda(casa) / "backup"


def _tem_backup(casa: Path) -> bool:
    return (_pasta_backup(casa) / "manifesto.json").exists()


def _ler_backup(backup: Path) -> tuple[list, dict, dict, dict]:
    """Returns (items, manifest, modes, targets), already checked against the copies."""
    if not (backup / "manifesto.json").exists():
        raise SemBackup(f"não há backup completo em {backup}")
    try:
        itens, manifesto, modos, alvos = (
            json.loads((backup / f"{nome}.json").read_text(encoding="utf-8"))
            for nome in ("itens", "manifesto", "modos", "alvos"))
        integro = (
            _retrato(backup / "arquivos", itens) == (manifesto, modos)
            and _retrato_alvos(modos, backup / "alvos") == _sem_destino(alvos)
            and all(isinstance(a["destino"], str) for a in alvos.values()))
    except (OSError, ValueError, LookupError, TypeError, AttributeError) as erro:
        raise BackupDanificado(f"backup ilegível em {backup}: {erro}") from erro
    if not integro:
        raise BackupDanificado(f"o backup em {backup} não confere com o manifesto")
    return itens, manifesto, modos, alvos


def _retrato(base: Path, itens: list[str]) -> tuple[dict[str, str | None], dict[str, str]]:
    """Sha256 and type with permissions of each item inside base, not following symlinks."""
    hashes, modos = {}, {}

    def visitar(rel: str) -> None:
        caminho = base / rel
        try:
            modo = caminho.lstat().st_mode
        except (FileNotFoundError, NotADirectoryError):
            hashes[rel] = None
            return
        permissoes = f"{stat.S_IMODE(modo):o}"
        conteudo = b""
        if stat.S_ISLNK(modo):
            conteudo = os.fsencode(os.readlink(caminho))
            modos[rel] = "link"
        elif stat.S_ISDIR(modo):
            modos[rel] = f"pasta {permissoes}"
            for nome in sorted(os.listdir(caminho)):
                visitar(f"{rel}/{nome}")
        else:
            if stat.S_ISREG(modo):  # reading a fifo would hang everything
                conteudo = caminho.read_bytes()
            modos[rel] = f"arquivo {permissoes}"
        hashes[rel] = hashlib.sha256(conteudo).hexdigest()

    for rel in itens:
        visitar(rel)
    return hashes, modos


def _retrato_alvos(modos: dict[str, str], base: Path) -> dict[str, dict]:
    """The state of the file behind each symlink. Broken ones are left out."""
    estados = {rel: _estado(base / rel) for rel, modo in modos.items() if modo == "link"}
    return {rel: estado for rel, estado in estados.items() if estado}


def _estado(caminho: Path) -> dict[str, str] | None:
    """Sha256 and permissions of a regular file (following symlinks), or None."""
    if not caminho.is_file():
        return None
    return {"sha256": hashlib.sha256(caminho.read_bytes()).hexdigest(),
            "modo": f"{stat.S_IMODE(caminho.stat().st_mode):o}"}


def _sem_destino(alvos: dict[str, dict]) -> dict[str, dict]:
    return {rel: {"sha256": a["sha256"], "modo": a["modo"]} for rel, a in alvos.items()}


def _restaurar_alvo(copia: Path, alvo: dict[str, str]) -> None:
    """Puts back a file that was behind a symlink, only if it changed."""
    destino = Path(alvo["destino"])
    if not destino.is_symlink():
        if _estado(destino) == {"sha256": alvo["sha256"], "modo": alvo["modo"]}:
            return  # nobody touched it, and it may not even be ours to write
        if destino.is_dir():
            raise IsADirectoryError(f"{destino} era um arquivo e virou uma pasta")
    _substituir(copia, destino)


def _substituir(copia: Path, destino: Path) -> None:
    """Puts a copy where destino is, which only leaves once the copy is ready."""
    novo, velho = _provisorio(destino), _de_lado(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    try:
        _apagar(novo)  # leftover from an interrupted swap
        _copiar(copia, novo)
        _firmar(novo)
        if os.path.lexists(destino) and (_pasta_real(destino) or _pasta_real(novo)):
            # you can't swap a folder in a single step
            _apagar(velho)
            os.replace(destino, velho)
            try:
                os.replace(novo, destino)
            except BaseException:
                os.replace(velho, destino)
                raise
        else:
            os.replace(novo, destino)
    except BaseException:
        _apagar(novo)
        raise
    _apagar(velho)
    _sincronizar(destino.parent)


def _tirar(caminho: Path) -> None:
    """Like _apagar, but makes sure it's gone from disk and cleans up interrupted swaps."""
    presentes = [item for item in (caminho, _provisorio(caminho), _de_lado(caminho))
                 if os.path.lexists(item)]
    for item in presentes:
        _apagar(item)
    if presentes:
        _sincronizar(caminho.parent)


def _pasta_real(caminho: Path) -> bool:
    """A real folder, not a symlink to one."""
    return caminho.is_dir() and not caminho.is_symlink()


def _copiar_itens(casa: Path, itens: list[str], destino: Path) -> None:
    for rel in itens:
        if os.path.lexists(casa / rel):
            (destino / rel).parent.mkdir(parents=True, exist_ok=True)
            _copiar(casa / rel, destino / rel)


def _copiar(origem: Path, destino: Path) -> None:
    """Copies an item without following symlinks, keeping permissions."""
    if _pasta_real(origem):
        shutil.copytree(origem, destino, symlinks=True)
    else:
        shutil.copy2(origem, destino, follow_symlinks=False)


def _apagar(caminho: Path) -> None:
    """Removes an item, if it's there. For a symlink, only the link goes."""
    if _pasta_real(caminho):
        # read-only folders wouldn't let go of what's inside
        for pasta, _, _ in os.walk(caminho):
            os.chmod(pasta, os.stat(pasta).st_mode | stat.S_IWUSR)
        shutil.rmtree(caminho)
    else:
        caminho.unlink(missing_ok=True)


def _gravar(caminho: Path, dados: dict | list) -> None:
    """Writes the JSON in one go: either the file is whole or it doesn't exist."""
    provisorio = caminho.with_suffix(".tmp")
    try:
        provisorio.write_text(json.dumps(dados, indent=2), encoding="utf-8")
        _por_no_lugar(provisorio, caminho)
        _sincronizar(caminho.parent)
    except BaseException:
        provisorio.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    # atualizar.py imports gratia.sistema. By running that same copy, its exceptions are the
    # same classes as the ones here. (Yes, I learned this the hard way.)
    from gratia import sistema
    sys.exit(sistema.main(sys.argv[1:]))
