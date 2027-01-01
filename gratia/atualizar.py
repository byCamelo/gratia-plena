"""Everything that came after the first version: icons, wallpaper, lock screen, animations.

planejar decides what to write, aplicar writes it. A fresh install runs both at the end;
atualizar brings just this part to people who already have the theme.

Golden rule: on an update, I only touch a key if it still has the value I left there (or
the one from before the theme, if I never touched it). Anything else is the user's choice
and stays that way.

Before changing anything, it all gets saved to antes-de-atualizar-YYYYMMDD-HHMMSS/:
  arquivos/, alvos/, *.json   the config, same format as the backup
  anterior/                   the theme files about to be replaced, the
                              uninstaller and the install record
Files that left the theme are only deleted once the new ones are in, and only if nobody
edited them. They go into that copy too.
Something broke halfway? It goes back to what was there before, not to the very first
backup, which is off limits. If the rollback is complete the folder goes away; if the
update worked, it stays.
"""

import contextlib
import filecmp
import json
import os
import re
import shutil
import signal
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from gratia import (estilo_do_plasma, estilo_dos_programas, icones, movimento, sistema,
                    tema_global)
from gratia.sistema import Esperar, Executar

Chave = tuple[str, tuple[str, ...], str]  # file, groups, key


def _por_chave(config: list[tuple[str, list[str], str, str]]) -> dict[Chave, str]:
    return {(arquivo, tuple(grupos), chave): valor
            for arquivo, grupos, chave, valor in config}


def _ligado(efeito: str) -> Chave:
    return ("kwinrc", ("Plugins",), f"{efeito}Enabled")


TEMA_DE_ICONES: Chave = ("kdeglobals", ("Icons",), "Theme")
ESQUEMA: Chave = ("kdeglobals", ("General",), "ColorScheme")
FATOR: Chave = ("kdeglobals", ("KDE",), "AnimationDurationFactor")
SUBIDA: Chave = ("kwinrc", ("Effect-slidingpopups",), "SlideInTime")
MOVIMENTO = _por_chave(movimento.CONFIG)
# Our effect does the job of these four, so it's all or nothing.
EFEITOS = {chave: MOVIMENTO[chave]
           for chave in map(_ligado, [movimento.ID, *movimento.SUBSTITUIDOS])}
BLOQUEIO = _por_chave(sistema.CONFIG_BLOQUEIO)
FUNDO_DO_BLOQUEIO, RELOGIO_ORIGINAL, RELOGIO_NOSSO = BLOQUEIO

# What the first version wrote to the keys this one also uses.
DEIXADO_PELA_1 = {TEMA_DE_ICONES: "breeze-dark"}

# The value of a missing key, so "missing" and "same as default" mean the same thing.
PADROES = {
    _ligado(movimento.ID): "false",
    **{_ligado(efeito): "true" for efeito in movimento.SUBSTITUIDOS},
    FUNDO_DO_BLOQUEIO: "org.kde.image",
    RELOGIO_ORIGINAL: "true",
}

ARQUIVO_DE_CORES = f"color-schemes/{tema_global.ESQUEMA}.colors"
TROCAR_ICONES = ["plasma-changeicons", icones.NOME]
KWIN_EFEITOS = ["qdbus-qt6", "org.kde.KWin", "/Effects"]
LER_SUBIDA = [*KWIN_EFEITOS, "org.kde.kwin.Effects.reconfigureEffect", "slidingpopups"]
# Right after starting, KWin sometimes can't see the new package yet. So we retry.
TENTATIVAS = 15
PAUSA = 2.0  # seconds between attempts
COPIA = 60  # how long copying the theme takes during an install, with room to spare

AREAS = "plasma-org.kde.plasma.desktop-appletsrc"  # where plasmashell saves the desktops
RODAR_SCRIPT = ["qdbus-qt6", "org.kde.plasmashell", "/PlasmaShell",
                "org.kde.PlasmaShell.evaluateScript"]
# desktops() returns the desktops of every screen and activity. Only change the one still
# showing the image from the first version.
TROCAR_PAPEL = """
const resposta = {trocadas: [], nossas: [], mantidas: []};
for (const area of desktops()) {
    if (area.wallpaperPlugin === "NOSSO") {
        resposta.nossas.push(area.id);
        continue;
    }
    area.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    const imagem = String(area.readConfig("Image", ""));
    if (area.wallpaperPlugin === "org.kde.image" && imagem.endsWith("/IMAGEM")) {
        area.wallpaperPlugin = "NOSSO";
        resposta.trocadas.push(area.id);
    } else {
        resposta.mantidas.push(area.id);
    }
}
print(JSON.stringify(resposta));
""".replace("NOSSO", estilo_do_plasma.ID).replace("IMAGEM", tema_global.WALLPAPER.partition("/")[2])


@dataclass
class Plano:
    """What's going to be written, and what we tell the user about it."""

    gravar: dict[Chave, str] = field(default_factory=dict)
    icones: bool = False
    cores: bool = False  # the scheme's colors changed, and it's the one in use
    efeito: bool = False
    papel: bool = False
    # what TROCAR_PAPEL answered; None means Plasma had no desktops yet
    areas: dict[str, list[int]] | None = None
    # for the record: what we wrote to each key. None: the user picked it
    valores: dict[str, str | None] = field(default_factory=dict)
    feitos: list[str] = field(default_factory=list)
    mantidos: list[str] = field(default_factory=list)
    # they left the theme, but the user edited them. They're the user's now
    deixados: list[Path] = field(default_factory=list)

    def vazio(self) -> bool:
        return not (self.gravar or self.icones or self.efeito or self.papel)


class _Config:
    """The values in effect: the user's or, failing that, the global theme's."""

    def __init__(self, raiz: Path, alvos: Path | None = None):
        # In the backup, whatever was behind a symlink lives in alvos/.
        self.bases = [base for base in (alvos, raiz) if base]
        self.lidos = {}

    def valor(self, chave: Chave) -> str | None:
        arquivo, grupos, nome = chave
        for rel in (arquivo, f"kdedefaults/{arquivo}"):
            entradas = self._ler(rel)
            if (grupos, nome) in entradas:
                return entradas[grupos, nome]
        return PADROES.get(chave)

    def dentro_de(self, arquivo: str, grupos: tuple[str, ...]) -> dict:
        """Everything in a group and in the groups inside it."""
        return {chave: valor for chave, valor in self._ler(arquivo).items()
                if chave[0][:len(grupos)] == grupos}

    def _ler(self, rel: str) -> dict[tuple[tuple[str, ...], str], str]:
        if rel not in self.lidos:
            caminho = next((base / rel for base in self.bases if (base / rel).is_file()),
                           None)
            self.lidos[rel] = _ler_config(
                caminho.read_text(encoding="utf-8", errors="replace") if caminho else "")
        return self.lidos[rel]


def _ler_config(texto: str) -> dict[tuple[tuple[str, ...], str], str]:
    """Reads a KDE config file and returns (groups, key) -> value."""
    entradas, grupos = {}, ()
    for linha in map(str.strip, texto.splitlines()):
        if linha.startswith("[") and linha.endswith("]"):
            grupos = tuple(g for g in linha[1:-1].split("][") if g != "$i")
        elif "=" in linha and not linha.startswith("#"):
            chave, _, valor = linha.partition("=")
            # Theme[$e]=...: that [$e] is a KDE marker, not part of the name
            entradas[grupos, re.sub(r"\[\$\w+\]$", "", chave.strip())] = valor.strip()
    return entradas


def planejar(casa: Path, registro: dict, novo: bool = False) -> Plano:
    """Decides what to write, without changing anything yet. With novo, adds all that's missing."""
    agora = _Config(casa / ".config")
    backup = sistema._pasta_backup(casa)
    antes = _Config(backup / "arquivos/.config", backup / "alvos/.config")
    anotados = {} if novo else registro["valores"]
    plano = Plano(valores=dict(anotados), papel=novo or not registro["papel"])

    def mudou(chave: Chave) -> bool:
        """The value there isn't ours, so the user changed it."""
        nome = _nome(chave)
        if nome in anotados:
            return anotados[nome] is None or agora.valor(chave) != anotados[nome]
        return agora.valor(chave) != DEIXADO_PELA_1.get(chave, antes.valor(chave))

    def decidir(assunto: str, chaves: dict[Chave, str], do_usuario: bool = False) -> bool:
        """True means "go ahead and write". Also logs the decision in the plan."""
        nomes = {_nome(chave): valor for chave, valor in chaves.items()}
        if all(agora.valor(chave) == valor for chave, valor in chaves.items()):
            for nome, valor in nomes.items():
                # It was like this before we showed up, so it's still the user's.
                plano.valores.setdefault(nome, valor if novo else None)
            return False
        if not novo and (do_usuario or any(map(mudou, chaves))):
            plano.valores.update(dict.fromkeys(nomes))
            plano.mantidos.append(assunto)
            return False
        plano.valores.update(nomes)
        plano.feitos.append(assunto)
        return True

    plano.icones = decidir("ícones", {TEMA_DE_ICONES: icones.NOME})
    plano.efeito = decidir("efeitos das janelas", EFEITOS)
    avulsas = {"velocidade das animações": FATOR, "subida da barra": SUBIDA}
    for assunto, chave in avulsas.items():
        valor = {chave: MOVIMENTO[chave]}
        if decidir(assunto, valor):
            plano.gravar |= valor

    if estilo_dos_programas.disponivel():
        estilo = _por_chave(estilo_dos_programas.CONFIG)
        if decidir("Configurações do sistema", estilo):
            plano.gravar |= estilo

    # Picking another lock screen image doesn't change the plugin, just its settings.
    fundo = {FUNDO_DO_BLOQUEIO: BLOQUEIO[FUNDO_DO_BLOQUEIO]}
    imagens = [config.dentro_de("kscreenlockerrc", ("Greeter", "Wallpaper"))
               for config in (agora, antes)]
    escolheu = _nome(FUNDO_DO_BLOQUEIO) not in anotados and imagens[0] != imagens[1]
    if decidir("tela de bloqueio", fundo, do_usuario=escolheu):
        plano.gravar |= fundo
    if plano.gravar.keys() & fundo or agora.valor(FUNDO_DO_BLOQUEIO) == estilo_do_plasma.ID:
        for chave in (RELOGIO_NOSSO, RELOGIO_ORIGINAL):
            valor = {chave: BLOQUEIO[chave]}
            if decidir("relógio do bloqueio", valor):
                plano.gravar |= valor
    else:  # with another background, hiding the original clock would leave no clock at all
        plano.valores.update(dict.fromkeys(map(_nome, (RELOGIO_NOSSO, RELOGIO_ORIGINAL))))
    plano.feitos = list(dict.fromkeys(plano.feitos))
    return plano


def _esquema_em_uso(casa: Path) -> str | None:
    """Empty doesn't count as a choice. The name has ended up only in the theme defaults before."""
    config = _Config(casa / ".config")
    return config.valor(ESQUEMA) or config.valor((f"kdedefaults/{ESQUEMA[0]}", *ESQUEMA[1:]))


def _nome(chave: Chave) -> str:
    """How the key is spelled in the install record."""
    arquivo, grupos, nome = chave
    return f"{arquivo} [{']['.join(grupos)}] {nome}"


def aplicar(plano: Plano, executar: Executar, esperar: Esperar) -> None:
    """Writes what the plan says. plasmashell has to be running."""
    if plano.cores:
        # kdeglobals keeps its own copy of the colors, and KDE's tool won't refresh it if the
        # scheme
        # is already the current one. The trick: blank the name. Then it does the work, and even
        # tells the running apps about it, GTK ones included.
        _gravar_chave(executar, ESQUEMA, "")
        executar(["plasma-apply-colorscheme", tema_global.ESQUEMA])
    for chave, valor in plano.gravar.items():
        _gravar_chave(executar, chave, valor)
    if plano.icones:
        executar(TROCAR_ICONES)
    executar(sistema.RECARREGAR_KWIN)
    if plano.efeito:
        _ligar_efeito(plano, executar, esperar)
    if SUBIDA in plano.gravar:
        sistema._tentar(executar, LER_SUBIDA, "a barra só muda na próxima sessão")
    if plano.papel:
        _trocar_papel(plano, executar, esperar)


def _gravar_chave(executar: Executar, chave: Chave, valor: str) -> None:
    arquivo, grupos, nome = chave
    executar(["kwriteconfig6", "--file", arquivo,
              *(parte for grupo in grupos for parte in ("--group", grupo)),
              "--key", nome, valor])


def _efeito(acao: str, nome: str) -> list[str]:
    return [*KWIN_EFEITOS, f"org.kde.kwin.Effects.{acao}", nome]


def _ligar_efeito(plano: Plano, executar: Executar, esperar: Esperar) -> None:
    """Swaps KWin's effects for ours, in the config and in the running session.

    The originals only leave once I'm sure ours is running. Having no animations at all is way
    worse than keeping the old ones.
    """
    nosso, *originais = EFEITOS
    _gravar_chave(executar, nosso, "true")
    if not _carregar_efeito(executar, esperar):
        _gravar_chave(executar, nosso, "false")
        try:  # it may have loaded and we just couldn't confirm it
            executar(_efeito("unloadEffect", movimento.ID))
        except Exception:
            pass
        for chave in originais:
            plano.valores.pop(_nome(chave), None)
        plano.valores[_nome(nosso)] = "false"  # so the next attempt knows it was us
        plano.feitos.remove("efeitos das janelas")
        sistema._dizer("Aviso: o KWin não ligou os efeitos novos das janelas, então "
                       "ficam os de antes. Para tentar de novo, saia da sessão, entre "
                       "e rode ./install.sh", sys.stderr)
        return
    for chave in originais:
        _gravar_chave(executar, chave, EFEITOS[chave])
    try:
        for efeito in movimento.SUBSTITUIDOS:
            executar(_efeito("unloadEffect", efeito))
    except Exception as erro:
        sistema._dizer("Aviso: até a próxima sessão, algumas janelas podem ter duas "
                       f"animações ao mesmo tempo ({erro})", sys.stderr)


def _carregar_efeito(executar: Executar, esperar: Esperar) -> bool:
    """Loads our effect and double-checks. You can't trust what loadEffect says: it returns
    "false" both when it failed and when it was already loaded. Thanks, KWin.
    """
    for tentativa in range(TENTATIVAS):
        if tentativa == 1:
            sistema._dizer("O KWin ainda não achou os efeitos novos. Esperando até meio "
                           "minuto.")
        if tentativa:
            esperar(PAUSA)
        try:
            executar(_efeito("loadEffect", movimento.ID))
            carregados = executar([*KWIN_EFEITOS, "org.kde.kwin.Effects.loadedEffects"])
        except Exception:
            return False
        if movimento.ID in carregados.split():
            return True
    return False


def repor_efeitos(casa: Path, executar: Executar) -> None:
    """Turns on, in the running session, the effects the restored config asks for."""
    config = _Config(casa / ".config")
    nomes = [movimento.ID, *movimento.SUBSTITUIDOS]
    ligados = [nome for nome in nomes if config.valor(_ligado(nome)) != "false"]
    try:
        # new ones in first, then the others out: never a moment without animations
        for nome in ligados:
            executar(_efeito("loadEffect", nome))
        for nome in nomes:
            if nome not in ligados:
                executar(_efeito("unloadEffect", nome))
        executar(LER_SUBIDA)
    except Exception as erro:
        sistema._dizer("Aviso: as animações das janelas só voltam ao que eram na "
                       f"próxima sessão ({erro})", sys.stderr)


def _trocar_papel(plano: Plano, executar: Executar, esperar: Esperar) -> None:
    """Swaps the wallpaper on desktops still showing our old image.

    A fresh plasmashell answers before loading the desktops. Zero means it's too early, not
    that there's nothing to change.
    """
    for tentativa in range(TENTATIVAS):
        if tentativa == 1:
            sistema._dizer("O Plasma ainda está abrindo. Esperando até meio minuto.")
        if tentativa:
            esperar(PAUSA)
        saida = executar([*RODAR_SCRIPT, TROCAR_PAPEL]).strip()
        try:
            areas = {nome: list(json.loads(saida)[nome])
                     for nome in ("trocadas", "nossas", "mantidas")}
        except (ValueError, LookupError, TypeError) as erro:
            raise sistema.ComandoFalhou("o Plasma não confirmou a troca do papel de "
                                        f"parede: {saida or 'sem resposta'}") from erro
        if any(areas.values()):
            plano.areas = areas
            break
    if plano.areas and plano.areas["mantidas"]:
        sistema._dizer(
            "Mantive o papel de parede que você escolheu. Para usar o do tema: botão "
            "direito na área de trabalho, Configurar área de trabalho e papel de "
            "parede, tipo Gratia Plena")


def confirmar_papel(casa: Path, plano: Plano) -> None:
    """After the panel restarts, only record the swap if it was really saved.

    Without that record, the next install just tries again.
    """
    if not plano.papel:
        return
    if plano.areas is None:
        sistema._dizer("Aviso: o papel de parede não mudou, porque o Plasma ainda estava "
                       "abrindo. Rode ./install.sh de novo daqui a pouco.", sys.stderr)
        return
    config = _Config(casa / ".config")
    salvas = all(
        config.valor((AREAS, ("Containments", str(area)), "wallpaperplugin")) == estilo_do_plasma.ID
        for area in plano.areas["trocadas"] + plano.areas["nossas"])
    if not salvas:
        sistema._dizer("Aviso: o Plasma não salvou a troca do papel de parede. Rode "
                       "./install.sh de novo para repeti-la.", sys.stderr)
        return
    if plano.areas["trocadas"]:
        plano.feitos.append("papel de parede")
    try:
        sistema._firmar_config(casa)
        sistema._gravar(sistema._caminho_registro(casa),
                        {**sistema._ler_registro(casa), "papel": True})
    except OSError:
        pass  # the swap worked; next run only checks it


def atualizar(casa: Path, build: Path, arquivos: list[str], executar: Executar,
              esperar: Esperar) -> None:
    """Brings what's new to an already installed theme. If it fails, back to how it was.

    Doesn't touch the panel, fonts, clock or window decorations. Colors only if the scheme
    changed and is still the one in use.
    """
    # Nothing changes until the copy is done, so a problem here just stops us.
    registro = sistema._ler_registro(casa)
    if registro["atualizando"]:
        _terminar_volta(casa, registro["atualizando"], executar, esperar)
        registro = sistema._ler_registro(casa)
    arquivos, registro = sistema._respeitar_lancador(casa, arquivos, registro)
    sistema._exigir_caminhos_livres(casa, arquivos, registro)
    sistema.fazer_backup(casa)  # this one already exists, just checking it
    plano = planejar(casa, registro)
    dados = sistema._pasta_dados(casa)
    trocar = [rel for rel in arquivos if not _iguais(build / rel, dados / rel)]
    if ARQUIVO_DE_CORES in trocar and _esquema_em_uso(casa) == tema_global.ESQUEMA:
        plano.cores = True
        plano.feitos.append("cores")
    apagar, plano.deixados = _os_que_sairam(casa, arquivos, registro)
    registro["arquivos"] = sorted({*registro["arquivos"]} & {*arquivos, *apagar})
    # it leaves before the others and comes back after them
    if any(map(sistema._do_papel, [*trocar, *apagar])):
        trocar = list(dict.fromkeys([*trocar, sistema.PRINCIPAL]))
    if registro["versao"] >= sistema.VERSAO and plano.vazio() and not trocar + apagar:
        with sistema._sinais(signal.SIG_IGN):
            sistema._copiar_desinstalador(casa)
            registro["somas"] = sistema._somas(build, arquivos)
            sistema._concluir_registro(casa, registro, plano.valores)
        sistema._dizer("O Gratia Plena já estava atualizado. Nada mudou")
        _contar_mantidos(plano)
        return

    copia, aplicando = sistema._nome_com_data(casa, "antes-de-atualizar"), False
    with sistema._sinais(sistema._interromper):
        try:
            try:
                _guardar(casa, copia, trocar + apagar, registro)
                registro["atualizando"] = copia.name
                sistema._gravar(sistema._caminho_registro(casa), registro)
                sistema._copiar_desinstalador(casa)
                registro = sistema._copiar_tema(casa, build, trocar, registro)
                pastas = _apagar_os_que_sairam(casa, apagar, registro["pastas"])
                aplicando = True
                aplicar(plano, executar, esperar)
                # Only the final record forgets what left. Before that, a half-done rollback may
                # have
                # brought some of it back.
                sistema._concluir_registro(casa, {
                    **registro, "pastas": pastas, "somas": sistema._somas(build, arquivos),
                    "arquivos": sorted({*registro["arquivos"]} - {*apagar})}, plano.valores)
            finally:
                sistema._ignorar_sinais()  # same reason as in instalar
        except BaseException as erro:
            try:
                if sistema._ler_registro(casa)["atualizando"] == copia.name or aplicando:
                    sistema._dizer("A atualização falhou. Voltando ao que estava antes "
                                   "dela.", sys.stderr)
                    if aplicando:
                        # The final record may already be written. If the rollback also stops
                        # halfway, the next run
                        # has to know there's a job to finish.
                        with contextlib.suppress(OSError):
                            sistema._gravar(sistema._caminho_registro(casa), registro)
                    _voltar(casa, copia, executar, esperar, aplicando)
                else:
                    sistema._apagar(copia)
            except sistema.BarraNaoVoltou as falha:
                erro.add_note(str(falha))
            except BaseException as falha:
                motivo = str(falha) or type(falha).__name__
                erro.add_note("\n".join([f"A volta também falhou: {motivo}",
                                         *getattr(falha, "__notes__", [])]))
            raise
        # Just once, and at the end: the service only takes three starts per minute. The
        # wallpaper
        # was already swapped with it running, and it saves that on exit. Also, pinned app icons
        # only
        # update this way.
        aviso = sistema._ligar_barra(executar, sistema.REINICIAR_BARRA)
        confirmar_papel(casa, plano)
    sistema._dizer("Gratia Plena atualizado")
    if plano.feitos:
        sistema._dizer(f"O que mudou: {', '.join(plano.feitos)}")
    elif trocar:
        sistema._dizer(f"O que mudou: {len(trocar)} arquivo(s) do tema")
    if apagar:
        sistema._dizer(f"Saíram {len(apagar)} arquivo(s) que o tema não usa mais")
    _contar_mantidos(plano)
    sistema._dizer(f"O que havia antes da atualização ficou em {copia}")
    sistema._dizer(sistema.PROXIMA_SESSAO)
    sistema._dizer(f"Para desfazer tudo, rode:\n  {sistema._comando_desfazer(casa)}")
    if aviso:
        raise sistema.BarraNaoVoltou(aviso)


def _contar_mantidos(plano: Plano) -> None:
    if plano.mantidos:
        sistema._dizer("Mantive o que você já tinha mudado: "
                       + ", ".join(dict.fromkeys(plano.mantidos)))
    if plano.deixados:
        sistema._dizer("Estes arquivos saíram do tema, mas ficam, porque mudaram depois da "
                       "instalação. Agora são seus:\n"
                       + "\n".join(f"  {caminho}" for caminho in plano.deixados))


def _os_que_sairam(casa: Path, arquivos: list[str],
                   registro: dict) -> tuple[list[str], list[Path]]:
    """Of what we installed and the new version no longer has: what to delete, what to keep."""
    dados, instalacoes = sistema._pasta_dados(casa), _instalacoes(casa)
    apagar, deixar = [], []
    for rel in sorted({*registro["arquivos"]} - {*arquivos}):
        if os.path.lexists(dados / rel):
            if _como_instalado(casa, rel, registro, instalacoes):
                apagar.append(rel)
            else:
                deixar.append(dados / rel)
    return apagar, deixar


def _como_instalado(casa: Path, rel: str, registro: dict, instalacoes: list[float]) -> bool:
    """Has anyone touched this file since we put it there?

    With a hash it's easy. Without one, go by the date: copying the theme stamps everything
    with the current time, right after the install starts. Any other time wasn't us.
    """
    alvo = sistema._pasta_dados(casa) / rel
    if alvo.is_symlink() or not alvo.is_file():
        return False
    if rel == icones.LANCADOR:
        return sistema._lancador_e_nosso(casa, registro)
    if rel in registro["somas"]:
        return sistema._estado(alvo)["sha256"] == registro["somas"][rel]
    return any(0 <= alvo.stat().st_mtime - comeco < COPIA for comeco in instalacoes)


def _instalacoes(casa: Path) -> list[float]:
    """When each install started: the first from the backup, the others from the copies."""
    comecos = [(sistema._pasta_backup(casa) / "manifesto.json").stat().st_mtime]
    for copia in sistema._guarda(casa).glob("antes-de-atualizar-*"):
        with contextlib.suppress(ValueError):  # something else with a similar name
            comecos.append(time.mktime(
                time.strptime(copia.name, "antes-de-atualizar-%Y%m%d-%H%M%S")))
    return comecos


def _apagar_os_que_sairam(casa: Path, apagar: list[str], pastas: list[str]) -> list[str]:
    """Runs with the new files already in place. Returns our folders that still exist."""
    dados = sistema._pasta_dados(casa)
    for rel in apagar:
        (dados / rel).unlink()
    pais = {pai.as_posix() for rel in apagar for pai in Path(rel).parents}
    ficam = []
    for rel in sorted(pastas, reverse=True):  # inside out
        if rel in pais and sistema._pasta_real(dados / rel) and not any(
                (dados / rel).iterdir()):
            (dados / rel).rmdir()
        else:
            ficam.append(rel)
    sistema._firmar_pastas(dados, apagar)
    return sorted(ficam)


def _iguais(novo: Path, atual: Path) -> bool:
    return (atual.is_file() and not atual.is_symlink()
            and filecmp.cmp(novo, atual, shallow=False))


def _guardar(casa: Path, copia: Path, trocar: list[str], registro: dict) -> None:
    """Copies everything the update might change. All of it, or nothing at all."""
    dados, guarda = sistema._pasta_dados(casa), sistema._guarda(casa)
    parcial = sistema._parcial(copia)
    try:
        parcial.mkdir(mode=0o700)
        sistema._copiar_estado(casa, sistema.ARQUIVOS, parcial)
        anterior = parcial / "anterior"
        anterior.mkdir()
        for nome in ("instalados.json", "desinstalar.sh", "gratia"):
            if os.path.lexists(guarda / nome):
                sistema._copiar(guarda / nome, anterior / nome)
        faltavam = []  # someone deleted these, so the rollback can't bring them back
        for rel in set(trocar) & set(registro["arquivos"]):
            if sistema._arquivo_ou_link(dados / rel):
                _ligar(dados / rel, anterior / "tema" / rel)
            else:
                faltavam.append(rel)
        sistema._gravar(anterior / "faltavam.json", faltavam)
        sistema._publicar(parcial, copia)
    except BaseException:
        sistema._apagar(parcial)
        raise


def _ligar(origem: Path, destino: Path) -> None:
    """A second name for the same file (hard link): takes no space, even on a full disk.

    It's safe because the theme is never overwritten in place: _copiar_tema always puts
    another file there.
    """
    destino.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(origem, destino, follow_symlinks=False)
    except OSError:  # this file system won't do it
        shutil.copy2(origem, destino, follow_symlinks=False)


def _terminar_volta(casa: Path, nome: str, executar: Executar, esperar: Esperar) -> None:
    """Finishes the rollback of an update that stopped halfway, in a later run."""
    copia = sistema._guarda(casa) / Path(nome).name
    if not copia.is_dir():
        return  # someone deleted the copy by hand. Work with what we've got
    sistema._dizer("Uma atualização anterior parou no meio. Voltando ao que estava "
                   "antes dela, para começar de novo.")
    _voltar(casa, copia, executar, esperar, aplicado=True, guardar=True)


def _voltar(casa: Path, copia: Path, executar: Executar, esperar: Esperar,
            aplicado: bool, guardar: bool = False) -> None:
    """Goes back to what's in the copy, then deletes it. If it stops halfway, just run it again.

    Without aplicado, only theme files changed and the panel doesn't even have to stop. With
    guardar, the current config is copied first, since the user may have changed things.
    Raises BarraNaoVoltou if the panel was the only problem.
    """
    diferentes, aviso = [], None
    with sistema._sinais(signal.SIG_IGN):
        try:
            try:
                if aplicado:
                    sistema._parar_barra(executar, esperar)
                guardado = sistema._guardar_estado(casa) if guardar else None
                sobras = _repor_tema(
                    casa, copia / "anterior",
                    antes_do_papel=lambda: aplicado and sistema._restaurar_so(
                        casa, copia, sistema.BLOQUEIO))
                if aplicado:
                    sistema.restaurar(casa, copia)
                    diferentes = sistema.conferir(casa, copia)
            finally:
                if aplicado:
                    aviso = sistema._ligar_barra(executar, sistema.LIGAR_BARRA)
            if diferentes or sobras:
                raise sistema.RestauracaoIncompleta(
                    "isto não voltou a ser como antes da atualização: "
                    + ", ".join(diferentes + sobras))
            if aplicado:
                for comando in (sistema.RECARREGAR_KWIN, sistema.AVISAR_CORES,
                                sistema.RELER_ICONES):
                    sistema._tentar(executar, comando,
                                    "alguns programas só mudam na próxima sessão")
                repor_efeitos(casa, executar)
            # Last of all, the old uninstaller (which has never heard of our effect) and the
            # record. As
            # long as the record says "atualizando", the rollback runs again.
            _repor_desinstalador(casa, copia / "anterior")
            sistema._substituir(copia / "anterior/instalados.json",
                                sistema._caminho_registro(casa))
        except BaseException as erro:
            erro.add_note(f"O que havia antes da atualização continua em {copia}\n"
                          "Rode ./install.sh de novo: ele primeiro termina de voltar.")
            if aviso:
                erro.add_note(aviso)
            raise
        sistema._dizer("Tudo voltou a ser como antes da atualização")
        if guardado:
            sistema._dizer(f"A configuração como estava agora ficou em {guardado}")
        try:
            sistema._apagar(copia)
        except OSError as erro:
            sistema._dizer(f"Aviso: {copia} não pôde ser apagada: {erro}", sys.stderr)
    if aviso:
        raise sistema.BarraNaoVoltou(aviso)


def _repor_tema(casa: Path, anterior: Path,
                antes_do_papel: Callable[[], None]) -> list[str]:
    """Removes the new files, brings back the old ones and reports what it couldn't remove."""
    dados, tema = sistema._pasta_dados(casa), anterior / "tema"
    antigo = sistema._ler_registro_em(anterior / "instalados.json")
    # First, out with what has to go. If the disk filled up, that frees some space.
    sobras = sistema._remover_tema(casa, menos=antigo, antes_do_papel=antes_do_papel)
    if (tema / sistema.PAPEL).exists():
        antes_do_papel()
        sistema._tirar_principal(dados)
    faltavam = json.loads((anterior / "faltavam.json").read_text(encoding="utf-8"))
    for rel in faltavam:
        (dados / rel).unlink(missing_ok=True)
    guardados = [caminho.relative_to(tema).as_posix() for caminho in tema.rglob("*")
                 if sistema._arquivo_ou_link(caminho)]
    for rel in sorted(guardados, key=sistema._ordem_de_chegada):
        guardado, atual = tema / rel, dados / rel
        if os.path.lexists(atual) and os.path.samestat(atual.lstat(), guardado.lstat()):
            continue  # never got replaced in the first place
        novo = sistema._provisorio(atual)
        sistema._apagar(novo)
        _ligar(guardado, novo)
        if rel == sistema.PRINCIPAL:
            sistema._firmar(dados / sistema.PAPEL)
        sistema._por_no_lugar(novo, atual)
    sistema._firmar_pastas(dados, guardados + faltavam)
    return sobras["arquivos"] + sobras["pastas"]


def _repor_desinstalador(casa: Path, anterior: Path) -> None:
    guarda = sistema._guarda(casa)
    for nome in ("desinstalar.sh", "gratia"):
        if os.path.lexists(anterior / nome):
            sistema._substituir(anterior / nome, guarda / nome)
        else:
            sistema._apagar(guarda / nome)
