"""The terminal: Konsole's colors and profile, and the bash prompt."""

import json
import shutil
from pathlib import Path

from gratia import paleta

NOME = "GratiaPlena"
ESQUEMA = f"konsole/{NOME}.colorscheme"
PERFIL = f"konsole/{NOME}.profile"
PROMPT = "gratiaplena-terminal/prompt.sh"
ORACOES = "gratiaplena-terminal/oracoes.webp"
BIBLIA = "gratiaplena-terminal/biblia"  # for the "ave" command
# Needs the blur, or the text from the window behind gets mixed up with the terminal's.
OPACIDADE = 0.88

# The sixteen terminal colors: (normal, bright), by palette name.
ANSI = [("noite", "prata_apagada"), ("rubi", "sel_rubi"), ("salvia", "sel_salvia"),
        ("ouro", "sel_ouro"), ("indicador", "icone_luz_escuro"), ("visitado", "sel_link"),
        ("celeste", "icone_celeste_claro"), ("silver", "icone_luz")]

PERFIL_TEXTO = f"""[Appearance]
ColorScheme={NOME}
Font=JetBrains Mono,11,-1,5,400,0,0,0,0,0,0,0,0,0,0,1
LineSpacing=2
BoldIntense=true
UseFontLineChararacters=true

[Cursor Options]
CursorShape=1

[General]
Name=Gratia Plena
Parent=FALLBACK/
TerminalColumns=108
TerminalRows=30
TerminalMargin=18

[Scrolling]
HistorySize=20000
ScrollBarPosition=2

[Terminal Features]
BlinkingCursorEnabled=true
"""


def gerar(tons: dict, destino: Path) -> None:
    """Writes to the destination what goes into ~/.local/share."""
    for arquivo in (ESQUEMA, PROMPT):
        (destino / arquivo).parent.mkdir(parents=True, exist_ok=True)
    (destino / ESQUEMA).write_text(_esquema(tons), encoding="utf-8")
    (destino / PERFIL).write_text(PERFIL_TEXTO, encoding="utf-8")
    for arquivo in (PROMPT, ORACOES):
        shutil.copyfile(paleta.RAIZ / "tema" / "terminal" / Path(arquivo).name, destino / arquivo)
    shutil.copytree(paleta.RAIZ / "tema" / "terminal" / "biblia", destino / BIBLIA, dirs_exist_ok=True)


def _esquema(tons: dict) -> str:
    def secao(nome: str, tom: str) -> str:
        return f"[{nome}]\nColor={','.join(map(str, paleta.rgb(tons[tom])))}\n"

    partes = [secao("Background", "obsidian"), secao("BackgroundIntense", "marinho"),
              secao("BackgroundFaint", "obsidian"), secao("Foreground", "silver"),
              secao("ForegroundIntense", "icone_luz"), secao("ForegroundFaint", "prata_apagada")]
    for i, (normal, intensa) in enumerate(ANSI):
        partes += [secao(f"Color{i}", normal), secao(f"Color{i}Intense", intensa),
                   secao(f"Color{i}Faint", normal)]
    partes.append(f"[General]\nDescription=Gratia Plena\nOpacity={OPACIDADE}\nBlur=true\n"
                  # Konsole only takes the full path. The image is pinned to the bottom right
                  # corner, where
                  # the Magnificat is.
                  f"ColorRandomization=false\nWallpaper={Path.home() / '.local/share' / ORACOES}\n"
                  "FillStyle=NoScaling\nAnchor=1,1\nWallpaperFlipType=NoFlip\n")
    return "\n".join(partes)


# --- From here on it's the home folder. Konsole and bash keep their settings outside the
# theme folders, so they have their own way in and out.

PERFIL_PADRAO = (".config/konsolerc", "Desktop Entry", "DefaultProfile")
# Konsole stores which toolbars are visible in a Qt binary blob, with no setting for it. This
# one says: no toolbar, no side panel.
JANELA = (".local/state/konsolestaterc", "MainWindow", "State")
SEM_BARRAS = (
    "AAAA/wAAAAD9AAAAAQAAAAAAAAAAAAAAAPwCAAAAAvsAAAAiAFEAdQBpAGMAawBDAG8AbQBtAGEAbgBk"
    "AHMARABvAGMAawAAAAAA/////wAAABMA////+wAAABwAUwBTAEgATQBhAG4AYQBnAGUAcgBEAG8AYwBr"
    "AAAAAAD/////AAAAEwD///8AAAAAAAAAAAAAAAQAAAAEAAAACAAAAAj8AAAAAQAAAAIAAAACAAAAFgBt"
    "AGEAaQBuAFQAbwBvAGwAQgBhAHIAAAAAAP////8AAAAAAAAAAAAAABwAcwBlAHMAcwBpAG8AbgBUAG8A"
    "bwBsAGIAYQByAAAAAAD/////AAAAAAAAAAA="
)
BASHRC_D = ".bashrc.d/gratiaplena.sh"
LINHA_BASH = (f"# Prompt do GRATIA PLENA. Apague este arquivo para voltar ao de antes.\n"
              f"[ -r ~/.local/share/{PROMPT} ] && . ~/.local/share/{PROMPT}\n")
GUARDADO = ".local/share/gratiaplena/terminal.json"


def ligar(casa: Path) -> str | None:
    """Switches Konsole and bash to the theme. Returns a warning, if there is one."""
    guardado = _ler_guardado(casa)
    # Each tweak happens only once. Whatever the user changes later stays their way.
    prompt = casa / BASHRC_D
    if "prompt" not in guardado:
        # A record without this key is from back when I didn't log the file. If it's not there,
        # the
        # user deleted it, and I respect that.
        if not guardado and not prompt.exists():
            prompt.parent.mkdir(exist_ok=True)
            prompt.write_text(LINHA_BASH, encoding="utf-8")
        guardado["prompt"] = True
        _gravar_guardado(casa, guardado)
    for nome, onde, valor in (("perfil", PERFIL_PADRAO, Path(PERFIL).name),
                              ("janela", JANELA, SEM_BARRAS)):
        if nome not in guardado:
            guardado[nome] = _valor(casa, onde)
            guardado[f"{nome}_havia"] = (casa / onde[0]).exists()
            _gravar_guardado(casa, guardado)
            _por(casa, onde, valor)
    try:
        le = not prompt.exists() or b".bashrc.d" in (casa / ".bashrc").read_bytes()
    except OSError:
        le = True  # no ~/.bashrc, so they don't use bash
    return None if le else (f"O seu ~/.bashrc não lê a pasta ~/.bashrc.d. Para usar o prompt "
                            f"do tema, acrescente a ele:\n  . ~/{BASHRC_D}")


def desligar(casa: Path) -> None:
    """Puts back what was there and removes the prompt. Later changes by the user stay put."""
    guardado = _ler_guardado(casa)
    # Konsole rewrites the window state all the time, so this one always goes back.
    for nome, onde, nosso in (("perfil", PERFIL_PADRAO, Path(PERFIL).name),
                              ("janela", JANELA, None)):
        if nosso is None and nome not in guardado or nosso and _valor(casa, onde) != nosso:
            continue
        _por(casa, onde, guardado.get(nome))
        # A file that was born with us and never got anything else leaves with us.
        if not guardado.get(f"{nome}_havia", True) and not any(
                linha.strip() and not linha.startswith("[") for linha in _linhas(casa, onde)):
            (casa / onde[0]).unlink(missing_ok=True)
            if not any((casa / onde[0]).parent.iterdir()):
                (casa / onde[0]).parent.rmdir()
    prompt = casa / BASHRC_D
    if prompt.is_file() and prompt.read_bytes() == LINHA_BASH.encode():
        prompt.unlink()
        if not any(prompt.parent.iterdir()):
            prompt.parent.rmdir()
    (casa / GUARDADO).unlink(missing_ok=True)  # last, so it can always be run again


def _ler_guardado(casa: Path) -> dict:
    try:
        guardado = json.loads((casa / GUARDADO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if "havia" in guardado:  # the way the first version wrote it
        guardado["perfil_havia"] = guardado.pop("havia")
    return guardado


def _gravar_guardado(casa: Path, guardado: dict) -> None:
    arquivo = casa / GUARDADO
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text(json.dumps(guardado) + "\n", encoding="utf-8")


def _linhas(casa: Path, onde: tuple) -> list[str]:
    """Anything that isn't UTF-8 goes through untouched, and _por writes it back byte by byte."""
    try:
        texto = (casa / onde[0]).read_bytes().decode("utf-8", "surrogateescape")
    except FileNotFoundError:
        return []
    return texto.removesuffix("\n").split("\n") if texto else []


def _achar(linhas: list[str], onde: tuple) -> tuple[int | None, int | None]:
    """The line of the group and the line of the key, if they exist."""
    grupo = chave = None
    for i, linha in enumerate(linhas):
        if linha.startswith("["):
            if grupo is not None:
                break
            grupo = i if linha.strip() == f"[{onde[1]}]" else None
        elif grupo is not None and linha.startswith(onde[2] + "="):
            chave = i
    return grupo, chave


def _valor(casa: Path, onde: tuple) -> str | None:
    linhas = _linhas(casa, onde)
    chave = _achar(linhas, onde)[1]
    return None if chave is None else linhas[chave].partition("=")[2]


def _por(casa: Path, onde: tuple, valor: str | None) -> None:
    """Writes the key (or removes it, with None) without touching the rest of the file."""
    linhas = _linhas(casa, onde)
    grupo, chave = _achar(linhas, onde)
    if chave is not None:
        linhas[chave:chave + 1] = [] if valor is None else [f"{onde[2]}={valor}"]
    elif valor is None:
        return
    else:
        if grupo is None:
            linhas += [""] * bool(linhas) + [f"[{onde[1]}]"]
            grupo = len(linhas) - 1
        linhas.insert(grupo + 1, f"{onde[2]}={valor}")
    arquivo = casa / onde[0]
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    novo = arquivo.with_name(f".{arquivo.name}.gratiaplena-novo")
    novo.write_bytes(("\n".join(linhas) + "\n").encode("utf-8", "surrogateescape"))
    if arquivo.exists():
        shutil.copymode(arquivo, novo)
    novo.replace(arquivo.resolve())
