#!/usr/bin/env python3
"""Collects the verses of tema/liturgia/evangelhos.txt in seven languages.

Usage: python3 arte/liturgia/montar_versiculos.py FOLDER

FOLDER has these files from github.com/scrollmapper/bible_databases (formats/json):
PorBLivre, DRC, SpaRV, FreCrampon, GerMenge, VulgClementine and RusSynodal. All of them are in the public
domain, except Bíblia Livre, which is CC BY 3.0. The result goes to tema/liturgia/versiculos.js.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from gratia.liturgia import FONTE, LIVROS, leituras  # noqa: E402

BIBLIAS = {"pt": "PorBLivre", "en": "DRC", "es": "SpaRV", "fr": "FreCrampon", "de": "GerMenge",
           "la": "VulgClementine", "ru": "RusSynodal"}
MAXIMO = 150  # letters that fit in the corner of the wallpaper
# Spelling from 1909 and one typo in the source.
ACERTOS = [(r"(?<=\s)á(?=\s)", "a", "es"), (r"(?<=\s)ó(?=\s)", "o", "es"), (r"\bfué\b", "fue", "es"),
           (r"\bdió\b", "dio", "es"), (r"\bseja o últimos\b", "seja o último", "pt"),
           (r"(?<=\w)\s+-(?=(?:[ao]s?|lhes?|se|me|te|nos|vos)\b)", "-", "pt"),
           (r"\bdie, Itself\b", "die, itself", "en")]
# Long verses that are worth more from the middle on.
COMECAM_EM = {
    "Jn 13:1": {"pt": "havendo amado", "en": "having loved", "es": "como había amado",
                "fr": "après avoir aimé", "la": "cum dilexisset"},
    "Jn 18:37": {"pt": "Tu dizes", "es": "Tú dices", "la": "Tu dicis"},
    "Mt 21:31": {"es": "De cierto", "la": "Amen dico"},
    "Jn 21:17": {"pt": "Senhor, tu", "en": "Lord, thou knowest", "es": "Señor, tú",
                 "fr": "Seigneur, ", "de": "Herr, du", "la": "Domine, tu"},
}
# The question is half of the beauty of these two.
COM_A_PERGUNTA = ("Lk 9:20", "Mk 8:29")
# Said between quotes, after a short introduction.
ENTRE_ASPAS = re.compile(r"^[^»«“\"]{5,110}[:,.]\s*[»«“\"]\s*(.{14,})$")

# "Jesus answered and said to them: ..." -> only what was said.
FALA = re.compile(
    r"^.{0,95}?\b(?:disse(?:-\w+)?|respondeu(?:-\w+)?|dizendo|perguntou(?:-\w+)?|diz|clamou"
    r"|sai(?:d|th)|saying|answered|say|cried"
    r"|dijo|díjoles?|dícele|dice|díceles|respondió|diciendo|diciéndoles?"
    r"|dit|répondit|disant|dirent|demanda"
    r"|sagte|antwortete|sprach|rief|fragte"
    r"|сказал[аи]?|говор(?:ит|ил|ят|я)|отвеча(?:л|ет)|спросил|dixit|ait|dicens|dicit|respondit|dicebat|dicentes|dixerunt|inquit)\b[^:,.!?»«“„]{0,40}[:,]\s*"
    r"[«“„\"‘']?\s*(?=[A-ZÀ-ÝÆА-ЯЁ¿¡])")


def na_vulgata(livro: str, capitulo: int, verso: int, lingua: str) -> tuple[int, int]:
    """Same verse, other number: the Vulgate and what follows it split a few chapters apart."""
    if livro == "Mk" and capitulo == 9:
        return (8, 39) if verso == 1 else (9, verso - 1)
    if livro == "Mt" and capitulo == 17 and verso >= 15:
        return capitulo, verso - 1
    if livro == "Jn" and capitulo == 6 and verso >= 52 and lingua != "fr":
        return capitulo, verso + 1
    if livro == "Mk" and (capitulo, verso) == (3, 11):
        return 3, 12
    return capitulo, verso


def limpar(texto: str, lingua: str, onde: str) -> str:
    texto = re.sub(r"[\[\]¶‹›]|<[^>]*>", "", texto)
    texto = re.sub(r"\s*\([^()]*\)", "", texto).replace("(", "").replace(")", "")
    comeco = COMECAM_EM.get(onde, {}).get(lingua)
    if comeco and comeco in texto:
        texto = texto[texto.index(comeco):]
    for errado, certo, qual in ACERTOS:
        if qual == lingua:
            texto = re.sub(errado, certo, texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    fala = ENTRE_ASPAS.match(texto)
    so_fala = fala[1] if fala else FALA.sub("", texto)
    if onde not in COM_A_PERGUNTA:
        # "No man, Lord. And Jesus said: ..." -> the answer is what matters.
        so_fala = FALA.sub("", re.sub(r"[«»“”„\"]", "", so_fala))
    if len(so_fala) >= 14:
        texto = so_fala
    texto = re.sub(r"[«»“”„\"]|\s–\s*$", "", texto)
    texto = re.sub(r"\s+", " ", texto).strip(" –‘’'")
    texto = re.sub(r"\s+([,.;:!?])", r"\1", texto) if lingua != "fr" else texto
    if len(texto) > MAXIMO:
        # Cuts where the sentence breathes.
        pausas = [m.end() for m in re.finditer(r"[.;:!?](?=\s)", texto[:MAXIMO])]
        virgulas = [m.start() for m in re.finditer(r",(?=\s)", texto[:MAXIMO])]
        if pausas and pausas[-1] >= 50:
            texto = texto[:pausas[-1]]
        elif virgulas:
            texto = texto[:virgulas[-1]] + "…"
    texto = re.sub(r"[,;:]$", ".", texto.strip(" «»“”„\"‘’'"))
    if texto[-1] not in ".!?…":
        texto += "."
    return texto[0].upper() + texto[1:]


def main(pasta: Path) -> None:
    versos = sorted({(livro, verso) for lista in leituras().values() for livro, _, verso in lista})
    textos = {}
    for lingua, arquivo in BIBLIAS.items():
        dados = json.loads((pasta / f"{arquivo}.json").read_text(encoding="utf-8"))
        livros = {livro["name"]: {c["chapter"]: {v["verse"]: v["text"] for v in c["verses"]}
                                  for c in livro["chapters"]} for livro in dados["books"]}
        textos[lingua] = {}
        for livro, verso in versos:
            capitulo, faixa = verso.split(":")
            inicio, _, fim = faixa.partition("-")
            # These break the sentence in half.
            if (f"{livro} {verso}", lingua) in (("Jn 12:24", "en"), ("Jn 12:24", "la"),
                                                ("Jn 12:24", "fr"), ("Jn 6:20", "de")):
                fim = str(int(inicio) + 1)
            partes = []
            for n in range(int(inicio), int(fim or inicio) + 1):
                c, v = int(capitulo), n
                if lingua in ("en", "la", "fr"):
                    c, v = na_vulgata(livro, c, v, lingua)
                partes.append(livros[LIVROS[livro]][c][v])
            textos[lingua][f"{livro} {verso}"] = limpar(" ".join(partes), lingua, f"{livro} {verso}")
    corpo = ",\n".join(f'"{lingua}": ' + json.dumps(t, ensure_ascii=False, indent=0)
                       for lingua, t in textos.items())
    (FONTE / "versiculos.js").write_text(
        ".pragma library\n// Made by arte/liturgia/montar_versiculos.py. The Portuguese text is the "
        "Bíblia Livre\n// (CC BY 3.0); the others are in the public domain.\n"
        f"var TEXTOS = {{\n{corpo}\n}};\n", encoding="utf-8")
    print(len(versos), "versículos em", len(textos), "línguas")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
