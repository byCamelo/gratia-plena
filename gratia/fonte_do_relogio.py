"""Makes the clock font: Cormorant Garamond with lining figures.

In the original Cormorant the "1" looks like an "I", which is no good on a clock. The
license (OFL) lets you share a modified version under another name. Meet Gratia Serif.
"""

import shutil
import subprocess
from pathlib import Path

PACOTE_FONTE = "catharsis-cormorant-garamond-fonts"
PACOTE_FONTTOOLS = "python3-fonttools"
LICENCA = Path("/usr/share/licenses") / PACOTE_FONTE / "OFL.txt"

FAMILIA, ESTILO = "Gratia Serif", "SemiBold"
NOME_COMPLETO = f"{FAMILIA} {ESTILO}"
POSTSCRIPT = f"{FAMILIA.replace(' ', '')}-{ESTILO}"
DESCRICAO = "Derivada da Cormorant Garamond, com os algarismos alinhados como padrão."

ORIGEM_FAMILIA = "Cormorant Garamond"
SEMIBOLD = "180"  # weight, on fontconfig's scale


class FonteAusente(Exception):
    """Some package needed to build the font is missing."""


def _faltando(o_que: str, pacote: str) -> FonteAusente:
    return FonteAusente(f"{o_que}. A fonte {FAMILIA} não foi gerada. Instale com\n"
                        f"  sudo dnf install {pacote}")


def _executar(comando: list[str]) -> str:
    return subprocess.run(comando, check=True, capture_output=True, text=True).stdout


def localizar(executar=_executar) -> Path:
    """Finds the installed Cormorant Garamond SemiBold file."""
    # If the font isn't there, fc-match quietly hands you another one. Always check.
    resposta = executar(["fc-match", "-f", "%{family}\n%{weight}\n%{file}",
                         f"{ORIGEM_FAMILIA}:semibold"]).split("\n")
    if (len(resposta) != 3 or ORIGEM_FAMILIA not in resposta[0].split(",")
            or resposta[1] != SEMIBOLD):
        raise _faltando(f"a {ORIGEM_FAMILIA} SemiBold não está instalada", PACOTE_FONTE)
    return Path(resposta[2])


def _algarismos_alinhados(fonte) -> dict[str, str]:
    """The swaps in the lnum feature: default figure -> lining figure."""
    gsub = fonte["GSUB"].table
    mapa = {}
    for registro in gsub.FeatureList.FeatureRecord:
        if registro.FeatureTag == "lnum":
            for indice in registro.Feature.LookupListIndex:
                for sub in gsub.LookupList.Lookup[indice].SubTable:
                    # type 7 (extension) is just a wrapper around the substitution
                    mapa.update(getattr(sub, "ExtSubTable", sub).mapping)
    return mapa


def _trocar_algarismos(fonte) -> None:
    alinhados = _algarismos_alinhados(fonte)
    padrao = fonte.getBestCmap()
    # Done only once: cmap subtables may share the same dictionary.
    novos = {codigo: alinhados[padrao[codigo]] for codigo in range(ord("0"), ord("9") + 1)}
    for tabela in fonte["cmap"].tables:
        if tabela.isUnicode():
            tabela.cmap.update(novos)


def _renomear(fonte) -> None:
    nomes = fonte["name"]
    # Each platform (Mac, Windows) has its own set of records.
    plataformas = {(r.platformID, r.platEncID, r.langID)
                   for r in nomes.names if r.nameID == 1}
    for plataforma in plataformas:
        def antigo(ident):
            registro = nomes.getName(ident, *plataforma)
            return registro.toUnicode() if registro else ""

        versao = antigo(3).rpartition(";")[0]
        descricao = "\n".join(filter(None, [antigo(10), DESCRICAO]))
        for ident, texto in [(1, FAMILIA), (2, ESTILO), (3, f"{versao};{POSTSCRIPT}"),
                             (4, NOME_COMPLETO), (6, POSTSCRIPT), (10, descricao),
                             (16, FAMILIA), (17, ESTILO)]:
            nomes.setName(texto, ident, *plataforma)

    if "CFF " in fonte:
        cff = fonte["CFF "].cff
        cff.fontNames = [POSTSCRIPT]
        topo = cff.topDictIndex[0]
        topo.FullName = NOME_COMPLETO
        if hasattr(topo, "FamilyName"):
            topo.FamilyName = FAMILIA


def gerar(origem: Path, destino: Path, licenca: Path = LICENCA) -> Path:
    """Writes the font and the license to fonts/ in the destination and returns the font."""
    try:
        from fontTools.ttLib import TTFont
    except ImportError as erro:
        raise _faltando("o fontTools não está instalado", PACOTE_FONTTOOLS) from erro
    if not licenca.is_file():
        raise _faltando(f"falta a licença {licenca}", PACOTE_FONTE)

    # With today's date inside, the file would change on every build.
    fonte = TTFont(origem, recalcTimestamp=False)
    _trocar_algarismos(fonte)
    _renomear(fonte)
    fonte["OS/2"].usWeightClass = 600
    if "DSIG" in fonte:
        del fonte["DSIG"]  # the original signature is no longer valid for a modified file

    pasta = destino / "fonts"
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / f"{POSTSCRIPT}{origem.suffix.lower()}"
    fonte.save(arquivo)
    shutil.copyfile(licenca, pasta / f"{FAMILIA.replace(' ', '')}-OFL.txt")
    return arquivo
