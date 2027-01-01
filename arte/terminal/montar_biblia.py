#!/usr/bin/env python3
"""Turns six whole Bibles into what the "ave" command reads: tema/terminal/biblia/LANGUAGE.xz, one
verse per line, as "Genesis 1:1<tab>In the beginning...".

Usage: python3 arte/terminal/montar_biblia.py FOLDER

FOLDER has the same files that arte/liturgia/montar_versiculos.py uses (it says where they come
from). Each language keeps the books and the numbers of its own translation.
"""

import json
import lzma
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RAIZ / "arte" / "liturgia"))
from montar_versiculos import ACERTOS, BIBLIAS  # noqa: E402

DESTINO = RAIZ / "tema" / "terminal" / "biblia"
# A few verses came glued to their neighbors. The longest real one, Esther 8:9, has 525 letters.
MAXIMO = 530

# The file's name for the book | pt | en | es | fr | de | la. The files also bring a few texts that
# aren't in the Bible (Laodiceans, the Prayer of Manasses...): not being here leaves them out.
LIVROS = """
Genesis|Gênesis|Genesis|Génesis|Genèse|Genesis|Genesis
Exodus|Êxodo|Exodus|Éxodo|Exode|Exodus|Exodus
Leviticus|Levítico|Leviticus|Levítico|Lévitique|Levitikus|Leviticus
Numbers|Números|Numbers|Números|Nombres|Numeri|Numeri
Deuteronomy|Deuteronômio|Deuteronomy|Deuteronomio|Deutéronome|Deuteronomium|Deuteronomium
Joshua|Josué|Joshua|Josué|Josué|Josua|Josue
Judges|Juízes|Judges|Jueces|Juges|Richter|Judicum
Ruth|Rute|Ruth|Rut|Ruth|Rut|Ruth
I Samuel|1 Samuel|1 Samuel|1 Samuel|1 Samuel|1 Samuel|I Regum
II Samuel|2 Samuel|2 Samuel|2 Samuel|2 Samuel|2 Samuel|II Regum
I Kings|1 Reis|1 Kings|1 Reyes|1 Rois|1 Könige|III Regum
II Kings|2 Reis|2 Kings|2 Reyes|2 Rois|2 Könige|IV Regum
I Chronicles|1 Crônicas|1 Chronicles|1 Crónicas|1 Chroniques|1 Chronik|I Paralipomenon
II Chronicles|2 Crônicas|2 Chronicles|2 Crónicas|2 Chroniques|2 Chronik|II Paralipomenon
Ezra|Esdras|Ezra|Esdras|Esdras|Esra|I Esdræ
Nehemiah|Neemias|Nehemiah|Nehemías|Néhémie|Nehemia|II Esdræ
Tobit|Tobias|Tobit|Tobías|Tobie|Tobit|Tobiæ
Judith|Judite|Judith|Judit|Judith|Judit|Judith
Esther|Ester|Esther|Ester|Esther|Ester|Esther
Job|Jó|Job|Job|Job|Hiob|Job
Psalms|Salmo|Psalm|Salmo|Psaume|Psalm|Psalmus
Proverbs|Provérbios|Proverbs|Proverbios|Proverbes|Sprüche|Proverbia
Ecclesiastes|Eclesiastes|Ecclesiastes|Eclesiastés|Ecclésiaste|Prediger|Ecclesiastes
Song of Solomon|Cântico dos Cânticos|Song of Songs|Cantar de los Cantares|Cantique des Cantiques|Hoheslied|Canticum Canticorum
Wisdom|Sabedoria|Wisdom|Sabiduría|Sagesse|Weisheit|Sapientia
Sirach|Eclesiástico|Sirach|Eclesiástico|Ecclésiastique|Jesus Sirach|Ecclesiasticus
Isaiah|Isaías|Isaiah|Isaías|Isaïe|Jesaja|Isaias
Jeremiah|Jeremias|Jeremiah|Jeremías|Jérémie|Jeremia|Jeremias
Lamentations|Lamentações|Lamentations|Lamentaciones|Lamentations|Klagelieder|Lamentationes
Baruch|Baruc|Baruch|Baruc|Baruch|Baruch|Baruch
Ezekiel|Ezequiel|Ezekiel|Ezequiel|Ézéchiel|Hesekiel|Ezechiel
Daniel|Daniel|Daniel|Daniel|Daniel|Daniel|Daniel
Hosea|Oseias|Hosea|Oseas|Osée|Hosea|Osee
Joel|Joel|Joel|Joel|Joël|Joel|Joël
Amos|Amós|Amos|Amós|Amos|Amos|Amos
Obadiah|Abdias|Obadiah|Abdías|Abdias|Obadja|Abdias
Jonah|Jonas|Jonah|Jonás|Jonas|Jona|Jonas
Micah|Miqueias|Micah|Miqueas|Michée|Micha|Michæas
Nahum|Naum|Nahum|Nahúm|Nahum|Nahum|Nahum
Habakkuk|Habacuque|Habakkuk|Habacuc|Habacuc|Habakuk|Habacuc
Zephaniah|Sofonias|Zephaniah|Sofonías|Sophonie|Zefanja|Sophonias
Haggai|Ageu|Haggai|Hageo|Aggée|Haggai|Aggæus
Zechariah|Zacarias|Zechariah|Zacarías|Zacharie|Sacharja|Zacharias
Malachi|Malaquias|Malachi|Malaquías|Malachie|Maleachi|Malachias
I Maccabees|1 Macabeus|1 Maccabees|1 Macabeos|1 Maccabées|1 Makkabäer|I Machabæorum
II Maccabees|2 Macabeus|2 Maccabees|2 Macabeos|2 Maccabées|2 Makkabäer|II Machabæorum
Matthew|Mateus|Matthew|Mateo|Matthieu|Matthäus|Matthæus
Mark|Marcos|Mark|Marcos|Marc|Markus|Marcus
Luke|Lucas|Luke|Lucas|Luc|Lukas|Lucas
John|João|John|Juan|Jean|Johannes|Joannes
Acts|Atos|Acts|Hechos|Actes|Apostelgeschichte|Actus Apostolorum
Romans|Romanos|Romans|Romanos|Romains|Römer|Ad Romanos
I Corinthians|1 Coríntios|1 Corinthians|1 Corintios|1 Corinthiens|1 Korinther|I ad Corinthios
II Corinthians|2 Coríntios|2 Corinthians|2 Corintios|2 Corinthiens|2 Korinther|II ad Corinthios
Galatians|Gálatas|Galatians|Gálatas|Galates|Galater|Ad Galatas
Ephesians|Efésios|Ephesians|Efesios|Éphésiens|Epheser|Ad Ephesios
Philippians|Filipenses|Philippians|Filipenses|Philippiens|Philipper|Ad Philippenses
Colossians|Colossenses|Colossians|Colosenses|Colossiens|Kolosser|Ad Colossenses
I Thessalonians|1 Tessalonicenses|1 Thessalonians|1 Tesalonicenses|1 Thessaloniciens|1 Thessalonicher|I ad Thessalonicenses
II Thessalonians|2 Tessalonicenses|2 Thessalonians|2 Tesalonicenses|2 Thessaloniciens|2 Thessalonicher|II ad Thessalonicenses
I Timothy|1 Timóteo|1 Timothy|1 Timoteo|1 Timothée|1 Timotheus|I ad Timotheum
II Timothy|2 Timóteo|2 Timothy|2 Timoteo|2 Timothée|2 Timotheus|II ad Timotheum
Titus|Tito|Titus|Tito|Tite|Titus|Ad Titum
Philemon|Filemom|Philemon|Filemón|Philémon|Philemon|Ad Philemonem
Hebrews|Hebreus|Hebrews|Hebreos|Hébreux|Hebräer|Ad Hebræos
James|Tiago|James|Santiago|Jacques|Jakobus|Jacobi
I Peter|1 Pedro|1 Peter|1 Pedro|1 Pierre|1 Petrus|I Petri
II Peter|2 Pedro|2 Peter|2 Pedro|2 Pierre|2 Petrus|II Petri
I John|1 João|1 John|1 Juan|1 Jean|1 Johannes|I Joannis
II John|2 João|2 John|2 Juan|2 Jean|2 Johannes|II Joannis
III John|3 João|3 John|3 Juan|3 Jean|3 Johannes|III Joannis
Jude|Judas|Jude|Judas|Jude|Judas|Judæ
Revelation of John|Apocalipse|Revelation|Apocalipsis|Apocalypse|Offenbarung|Apocalypsis
"""


def nomes() -> dict[str, dict[str, str]]:
    """language -> {the file's name for the book: the real one}"""
    linhas = [linha.split("|") for linha in LIVROS.strip().splitlines()]
    return {lingua: {linha[0]: linha[i + 1] for linha in linhas} for i, lingua in enumerate(BIBLIAS)}


def limpar(texto: str, lingua: str, comuns: set[str]) -> str:
    """Only the verse, with no notes from the editor. Empty if there's nothing left.

    "comuns" has every word this translation writes in lowercase, to tell a name from a shout.
    """
    texto = texto.split("/fn")[0]
    texto = re.sub(r"\((?:Selah|Pausa)\.?\)|\(\*[^)]*\)?|\(\d+\w? Vulgate\)|\b2b ", "", texto)
    if lingua == "de":  # Menge explains himself between parentheses all the time
        texto = re.sub(r"\.\.\d.*$", ".", texto)
        for _ in range(2):  # sometimes one inside the other
            texto = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", "", texto)
        texto = texto.replace("=", "")
    if lingua == "fr":  # the Hebrew letters of the alphabet psalms
        texto = re.sub(r"^[A-Z]{2,7}\. ", "", texto)
        if re.search(r"\bA lire\b|Vulgate|\(Est \d", texto):
            return ""
    # Quotes open in one verse and close in another, so a lone verse is better without them.
    texto = re.sub(r"[«»‹›“”„\"\[\]{}<>*#]", "", texto).replace("´", "’")
    if texto.count("(") != texto.count(")") or re.fullmatch(r"\s*\([^()]*\)\W*", texto):
        texto = re.sub(r"[()]", "", texto)
    for errado, certo, qual in (*ACERTOS, (r"(?<=\s)é(?=\s)", "e", "es"), (r"(?<=\s)ú(?=\s)", "u", "es")):
        if qual == lingua:
            texto = re.sub(errado, certo, texto)
    texto = re.sub(r"\s+", " ", texto)
    texto = re.sub(r" +([,.;:!?)])", r"\1", texto).strip(" –—-")
    if lingua in ("es", "fr"):  # chapters start LIKE this
        texto = re.sub(r"^\W*[^\W\d_]+(?: [^\W\d_]{2,})*", lambda m: " ".join(
            p if p != p.upper() else p.lower() if i and p.lower() in comuns else p.capitalize()
            for i, p in enumerate(m[0].split(" "))), texto)
    if not re.search(r"[^\W\d_]{2}", texto):
        return ""
    # The sentence often goes on in the next verse.
    texto = re.sub(r"[,;:]$", "", texto)
    if texto[-1] not in ".!?…)’'":
        texto += "…"
    inicio = re.search(r"\w", texto).start()
    return texto[:inicio] + texto[inicio].upper() + texto[inicio + 1:]


def versos(dados: dict, lingua: str):
    livros = nomes()[lingua]
    comuns = {palavra for livro in dados["books"] for capitulo in livro["chapters"]
              for verso in capitulo["verses"]
              for palavra in re.findall(r"[^\W\d_]+", verso["text"]) if palavra == palavra.lower()}
    separa = ":" if lingua == "en" else ","
    for livro in dados["books"]:
        if livro["name"] not in livros:
            continue
        for capitulo in livro["chapters"]:
            for verso in capitulo["verses"]:
                texto = limpar(verso["text"], lingua, comuns)
                if texto and len(texto) <= MAXIMO:
                    yield f"{livros[livro['name']]} {capitulo['chapter']}{separa}{verso['verse']}", texto


def montar(arquivo: Path, lingua: str) -> str:
    dados = json.loads(arquivo.read_text(encoding="utf-8"))
    linhas = [f"{onde}\t{texto}\n" for onde, texto in versos(dados, lingua)]
    pronto = lzma.compress("".join(linhas).encode(), preset=9)
    (DESTINO / f"{lingua}.xz").write_bytes(pronto)
    return f"{lingua}: {len(linhas)} versículos, {len(pronto) / 1e6:.1f} MB"


def main(pasta: Path) -> None:
    DESTINO.mkdir(exist_ok=True)
    with ProcessPoolExecutor(3) as fila:
        for recado in fila.map(montar, [pasta / f"{a}.json" for a in BIBLIAS.values()], BIBLIAS):
            print(recado)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
