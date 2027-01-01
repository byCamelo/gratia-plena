#!/usr/bin/env python3
"""Turns seven whole Bibles into what the "ave" command reads: tema/terminal/biblia/LANGUAGE.xz, one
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

# The file's name for the book | pt | en | es | fr | de | la | ru. The files also bring a few texts that
# aren't in the Bible (Laodiceans, the Prayer of Manasses...): not being here leaves them out.
# The apostles and evangelists go by what they are: saints.
LIVROS = """
Genesis|Gênesis|Genesis|Génesis|Genèse|Genesis|Genesis|Бытие
Exodus|Êxodo|Exodus|Éxodo|Exode|Exodus|Exodus|Исход
Leviticus|Levítico|Leviticus|Levítico|Lévitique|Levitikus|Leviticus|Левит
Numbers|Números|Numbers|Números|Nombres|Numeri|Numeri|Числа
Deuteronomy|Deuteronômio|Deuteronomy|Deuteronomio|Deutéronome|Deuteronomium|Deuteronomium|Второзаконие
Joshua|Josué|Joshua|Josué|Josué|Josua|Josue|Иисус Навин
Judges|Juízes|Judges|Jueces|Juges|Richter|Judicum|Судей
Ruth|Rute|Ruth|Rut|Ruth|Rut|Ruth|Руфь
I Samuel|1 Samuel|1 Samuel|1 Samuel|1 Samuel|1 Samuel|I Regum|1 Царств
II Samuel|2 Samuel|2 Samuel|2 Samuel|2 Samuel|2 Samuel|II Regum|2 Царств
I Kings|1 Reis|1 Kings|1 Reyes|1 Rois|1 Könige|III Regum|3 Царств
II Kings|2 Reis|2 Kings|2 Reyes|2 Rois|2 Könige|IV Regum|4 Царств
I Chronicles|1 Crônicas|1 Chronicles|1 Crónicas|1 Chroniques|1 Chronik|I Paralipomenon|1 Паралипоменон
II Chronicles|2 Crônicas|2 Chronicles|2 Crónicas|2 Chroniques|2 Chronik|II Paralipomenon|2 Паралипоменон
Ezra|Esdras|Ezra|Esdras|Esdras|Esra|I Esdræ|Ездра
Nehemiah|Neemias|Nehemiah|Nehemías|Néhémie|Nehemia|II Esdræ|Неемия
Tobit|Tobias|Tobit|Tobías|Tobie|Tobit|Tobiæ|Товит
Judith|Judite|Judith|Judit|Judith|Judit|Judith|Иудифь
Esther|Ester|Esther|Ester|Esther|Ester|Esther|Есфирь
Job|Jó|Job|Job|Job|Hiob|Job|Иов
Psalms|Salmo|Psalm|Salmo|Psaume|Psalm|Psalmus|Псалом
Proverbs|Provérbios|Proverbs|Proverbios|Proverbes|Sprüche|Proverbia|Притчи
Ecclesiastes|Eclesiastes|Ecclesiastes|Eclesiastés|Ecclésiaste|Prediger|Ecclesiastes|Екклесиаст
Song of Solomon|Cântico dos Cânticos|Song of Songs|Cantar de los Cantares|Cantique des Cantiques|Hoheslied|Canticum Canticorum|Песнь Песней
Wisdom|Sabedoria|Wisdom|Sabiduría|Sagesse|Weisheit|Sapientia|Премудрость Соломона
Sirach|Eclesiástico|Sirach|Eclesiástico|Ecclésiastique|Jesus Sirach|Ecclesiasticus|Сирах
Isaiah|Isaías|Isaiah|Isaías|Isaïe|Jesaja|Isaias|Исаия
Jeremiah|Jeremias|Jeremiah|Jeremías|Jérémie|Jeremia|Jeremias|Иеремия
Lamentations|Lamentações|Lamentations|Lamentaciones|Lamentations|Klagelieder|Lamentationes|Плач Иеремии
Baruch|Baruc|Baruch|Baruc|Baruch|Baruch|Baruch|Варух
Ezekiel|Ezequiel|Ezekiel|Ezequiel|Ézéchiel|Hesekiel|Ezechiel|Иезекииль
Daniel|Daniel|Daniel|Daniel|Daniel|Daniel|Daniel|Даниил
Hosea|Oseias|Hosea|Oseas|Osée|Hosea|Osee|Осия
Joel|Joel|Joel|Joel|Joël|Joel|Joël|Иоиль
Amos|Amós|Amos|Amós|Amos|Amos|Amos|Амос
Obadiah|Abdias|Obadiah|Abdías|Abdias|Obadja|Abdias|Авдий
Jonah|Jonas|Jonah|Jonás|Jonas|Jona|Jonas|Иона
Micah|Miqueias|Micah|Miqueas|Michée|Micha|Michæas|Михей
Nahum|Naum|Nahum|Nahúm|Nahum|Nahum|Nahum|Наум
Habakkuk|Habacuque|Habakkuk|Habacuc|Habacuc|Habakuk|Habacuc|Аввакум
Zephaniah|Sofonias|Zephaniah|Sofonías|Sophonie|Zefanja|Sophonias|Софония
Haggai|Ageu|Haggai|Hageo|Aggée|Haggai|Aggæus|Аггей
Zechariah|Zacarias|Zechariah|Zacarías|Zacharie|Sacharja|Zacharias|Захария
Malachi|Malaquias|Malachi|Malaquías|Malachie|Maleachi|Malachias|Малахия
I Maccabees|1 Macabeus|1 Maccabees|1 Macabeos|1 Maccabées|1 Makkabäer|I Machabæorum|1 Маккавейская
II Maccabees|2 Macabeus|2 Maccabees|2 Macabeos|2 Maccabées|2 Makkabäer|II Machabæorum|2 Маккавейская
Matthew|São Mateus|St. Matthew|San Mateo|Saint Matthieu|St. Matthäus|Sanctus Matthæus|Святой Матфей
Mark|São Marcos|St. Mark|San Marcos|Saint Marc|St. Markus|Sanctus Marcus|Святой Марк
Luke|São Lucas|St. Luke|San Lucas|Saint Luc|St. Lukas|Sanctus Lucas|Святой Лука
John|São João|St. John|San Juan|Saint Jean|St. Johannes|Sanctus Joannes|Святой Иоанн
Acts|Atos|Acts|Hechos|Actes|Apostelgeschichte|Actus Apostolorum|Деяния
Romans|Romanos|Romans|Romanos|Romains|Römer|Ad Romanos|Римлянам
I Corinthians|1 Coríntios|1 Corinthians|1 Corintios|1 Corinthiens|1 Korinther|I ad Corinthios|1 Коринфянам
II Corinthians|2 Coríntios|2 Corinthians|2 Corintios|2 Corinthiens|2 Korinther|II ad Corinthios|2 Коринфянам
Galatians|Gálatas|Galatians|Gálatas|Galates|Galater|Ad Galatas|Галатам
Ephesians|Efésios|Ephesians|Efesios|Éphésiens|Epheser|Ad Ephesios|Ефесянам
Philippians|Filipenses|Philippians|Filipenses|Philippiens|Philipper|Ad Philippenses|Филиппийцам
Colossians|Colossenses|Colossians|Colosenses|Colossiens|Kolosser|Ad Colossenses|Колоссянам
I Thessalonians|1 Tessalonicenses|1 Thessalonians|1 Tesalonicenses|1 Thessaloniciens|1 Thessalonicher|I ad Thessalonicenses|1 Фессалоникийцам
II Thessalonians|2 Tessalonicenses|2 Thessalonians|2 Tesalonicenses|2 Thessaloniciens|2 Thessalonicher|II ad Thessalonicenses|2 Фессалоникийцам
I Timothy|1 Timóteo|1 Timothy|1 Timoteo|1 Timothée|1 Timotheus|I ad Timotheum|1 Тимофею
II Timothy|2 Timóteo|2 Timothy|2 Timoteo|2 Timothée|2 Timotheus|II ad Timotheum|2 Тимофею
Titus|Tito|Titus|Tito|Tite|Titus|Ad Titum|Титу
Philemon|Filemom|Philemon|Filemón|Philémon|Philemon|Ad Philemonem|Филимону
Hebrews|Hebreus|Hebrews|Hebreos|Hébreux|Hebräer|Ad Hebræos|Евреям
James|São Tiago|St. James|Santiago|Saint Jacques|St. Jakobus|Sancti Jacobi|Святой Иаков
I Peter|1 São Pedro|1 St. Peter|1 San Pedro|1 Saint Pierre|1 St. Petrus|I Sancti Petri|1 Святого Петра
II Peter|2 São Pedro|2 St. Peter|2 San Pedro|2 Saint Pierre|2 St. Petrus|II Sancti Petri|2 Святого Петра
I John|1 São João|1 St. John|1 San Juan|1 Saint Jean|1 St. Johannes|I Sancti Joannis|1 Святого Иоанна
II John|2 São João|2 St. John|2 San Juan|2 Saint Jean|2 St. Johannes|II Sancti Joannis|2 Святого Иоанна
III John|3 São João|3 St. John|3 San Juan|3 Saint Jean|3 St. Johannes|III Sancti Joannis|3 Святого Иоанна
Jude|São Judas|St. Jude|San Judas|Saint Jude|St. Judas|Sancti Judæ|Святой Иуда
Revelation of John|Apocalipse|Revelation|Apocalipsis|Apocalypse|Offenbarung|Apocalypsis|Откровение
"""


def nomes() -> dict[str, dict[str, str]]:
    """language -> {the file's name for the book: the real one}"""
    linhas = [linha.split("|") for linha in LIVROS.strip().splitlines()]
    return {lingua: {linha[0]: linha[i + 1] for linha in linhas} for i, lingua in enumerate(BIBLIAS)}


def limpar(texto: str, lingua: str, comuns: set[str]) -> str:
    """Only the verse, with no notes from the editor. Empty if there's nothing left.

    "comuns" has every word this translation writes in lowercase, to tell a name from a shout.
    """
    texto = re.sub(r"<(note|title)\b.*?</\1>", "", texto.split("/fn")[0])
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
    separa = ":" if lingua in ("en", "ru") else ","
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
