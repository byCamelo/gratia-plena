"""The Gospel of the day: the calendar, the list of readings and the verses."""

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from gratia import liturgia

FONTE = liturgia.FONTE

# Days that are easy to get wrong, checked against published calendars.
DIAS = {
    "US": {
        "2026-01-04": "Mt 2:1-12",        # Epiphany
        "2026-02-18": "Mt 6:1-6,16-18",   # Ash Wednesday
        "2026-03-25": "Lk 1:26-38",       # Annunciation
        "2026-04-05": "Jn 20:1-9",        # Easter
        "2026-06-12": "Mt 11:25-30",      # Sacred Heart
        "2026-06-13": "Mt 5:33-37",       # Saint Anthony sends the Immaculate Heart away
        "2026-08-03": "Mt 14:22-36",      # year A, the week that moves up
        "2026-11-22": "Mt 25:31-46",      # Christ the King
        "2027-03-28": "Jn 20:1-9",        # Easter
        "2027-11-29": "Mt 8:5-11",        # Advent, but still November
        "2027-12-25": "Jn 1:1-18",
        "2028-12-08": "Lk 1:26-38",
        "2024-12-09": "Lk 1:26-38",       # the 8th was a Sunday of Advent
        "2024-04-08": "Lk 1:26-38",       # the 25th of March was in Holy Week
        "2018-01-08": "Mk 1:7-11",        # Epiphany on the 7th pushes the Baptism to Monday
    },
    "BR": {
        "2027-01-01": "Lk 2:16-21",       # Mary, Mother of God
        "2026-10-12": "Jn 2:1-11",        # Our Lady of Aparecida
        "2026-06-04": "Jn 6:51-58",       # Corpus Christi stays on Thursday
        "2026-08-16": "Lk 1:39-56",       # the Assumption goes to Sunday
        "2026-08-15": "Mt 19:13-15",
        "2025-06-29": "Mt 16:13-19",      # Peter and Paul
        "2026-07-16": "Mt 12:46-50",      # Our Lady of Mount Carmel
    },
    "IT": {"2026-01-06": "Mt 2:1-12", "2026-01-04": "Jn 1:1-18"},
}


@unittest.skipUnless(shutil.which("gjs"), "AVISO: falta o gjs")
class TesteCalendario(unittest.TestCase):
    def js(self, expressao):
        codigo = (FONTE / "calendario.js").read_text(encoding="utf-8").replace(".pragma library", "")
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as arquivo:
            arquivo.write(f"{codigo}\nprint(JSON.stringify({expressao}));")
            arquivo.flush()
            fim = subprocess.run(["gjs", arquivo.name], capture_output=True, text=True, timeout=60)
        self.assertEqual(fim.returncode, 0, fim.stderr)
        return json.loads(fim.stdout)

    def test_dias_dificeis(self):
        lista = liturgia.leituras()
        for pais, dias in DIAS.items():
            saidas = self.js(f"{json.dumps(list(dias))}.map(d => "
                             f"evangelho(...d.split('-').map(Number), '{pais}'))")
            for (dia, esperada), s in zip(dias.items(), saidas, strict=True):
                with self.subTest(pais=pais, dia=dia):
                    livro, trecho, _ = lista[s["chave"]][s["posicao"]]
                    self.assertEqual(f"{livro} {trecho}", esperada)

    def test_nenhum_dia_sem_evangelho_em_cem_anos(self):
        usados = self.js("""[...new Set(["BR", "US", "IT", "PT", "FR", "PL", ""].flatMap(p => {
            const r = [];
            for (let n = dia(2020, 1, 1); n < dia(2120, 1, 1); n++) {
                const d = new Date(n * DIA);
                const e = evangelho(d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate(), p);
                r.push(e.chave + " " + e.posicao);
            }
            return r;
        }))]""")
        lista = liturgia.leituras()
        for usado in usados:
            chave, posicao = usado.split()
            self.assertIn(chave, lista)
            self.assertIn(int(posicao), range(len(lista[chave])), usado)
        # and nothing in the list is there for nothing
        self.assertEqual(set(lista) - {u.split()[0] for u in usados}, set())


class TesteVersiculos(unittest.TestCase):
    def test_todos_em_todas_as_linguas(self):
        texto = (FONTE / "versiculos.js").read_text(encoding="utf-8")
        linguas = json.loads("{" + texto.split("var TEXTOS = {", 1)[1].rsplit("};", 1)[0] + "}")
        self.assertEqual(set(linguas), {"pt", "en", "es", "fr", "de", "la", "ru"})
        pedidos = {f"{livro} {verso}" for lista in liturgia.leituras().values()
                   for livro, _, verso in lista}
        for lingua, versos in linguas.items():
            self.assertEqual(set(versos), pedidos, lingua)
            for onde, verso in versos.items():
                with self.subTest(lingua=lingua, onde=onde):
                    self.assertTrue(10 <= len(verso) <= 155, verso)
                    self.assertRegex(verso, r"^[¿¡]?[^\W\da-z]")
                    self.assertRegex(verso, r"[.!?…]$")
                    self.assertNotRegex(verso, r"[\[\]()<>«»\"]|  ")

    def test_opcoes_de_lingua(self):
        """The settings page offers every language that has verses, and no other."""
        texto = (FONTE / "versiculos.js").read_text(encoding="utf-8")
        pagina = (FONTE.parent / "wallpaper/contents/ui/config.qml").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r'lingua: "(\w*)"', pagina)),
                         {""} | set(re.findall(r'^"?(\w\w)"?: \{', texto, re.M)))

    def test_versiculo_de_fora_da_leitura_e_recusado(self):
        with self.assertRaises(ValueError):
            liturgia._capitulo("5:1-12", 13)
        self.assertEqual(liturgia._capitulo("9:35-10:1,5-8", 37), 9)
        self.assertEqual(liturgia._capitulo("9:35-10:1,5-8", 7), 10)


class TestePais(unittest.TestCase):
    def test_pelo_fuso(self):
        with tempfile.TemporaryDirectory() as pasta:
            zona = Path(pasta, "zoneinfo/America/Sao_Paulo")
            zona.parent.mkdir(parents=True)
            zona.touch()
            fuso = Path(pasta, "localtime")
            fuso.symlink_to(zona)
            lista = Path(pasta, "zone.tab")
            lista.write_text("# nada\nBR\t-2332-04637\tAmerica/Sao_Paulo\tBrazil\n")
            self.assertEqual(liturgia.pais(fuso, lista), "BR")
            lista.write_text("")
            self.assertEqual(liturgia.pais(fuso, lista), "")
            self.assertEqual(liturgia.pais(Path(pasta, "nada"), lista), "")


if __name__ == "__main__":
    unittest.main()
