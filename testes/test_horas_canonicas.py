"""Which canonical hour it is, and how far into it (horas_canonicas.js), run in gjs."""

import json
import shutil
import subprocess
import unittest

from testes.casa_temporaria import RAIZ

HORAS_JS = RAIZ / "tema" / "wallpaper" / "contents" / "ui" / "horas_canonicas.js"
INICIOS = {"matinas": 0, "laudes": 330, "sexta": 660, "vesperas": 1050, "completas": 1260}
NOMES = list(INICIOS)


def biblioteca():
    """The code in horas_canonicas.js without the directive only QML understands."""
    primeira, resto = HORAS_JS.read_text(encoding="utf-8").split("\n", 1)
    if primeira != ".pragma library":
        raise AssertionError(f"horas_canonicas.js começa com {primeira!r}")
    return resto


def em_gjs(expressao):
    codigo = f"{biblioteca()}\nprint(JSON.stringify({expressao}));"
    fim = subprocess.run(["gjs", "-c", codigo], capture_output=True, text=True)
    if fim.returncode != 0 or fim.stderr:
        raise AssertionError(f"gjs saiu com {fim.returncode}: {fim.stderr}")
    return json.loads(fim.stdout)


def estados(*minutos):
    return em_gjs(f"{json.dumps(minutos)}.map(estado)")


def estado(minutos):
    return estados(minutos)[0]


@unittest.skipUnless(shutil.which("gjs"), "AVISO: falta o gjs")
class TestHoras(unittest.TestCase):
    def assertParada(self, e, nome):
        self.assertEqual((e["de"], e["para"], e["mistura"]), (nome, nome, 1))

    def test_constantes(self):
        self.assertEqual(em_gjs("[HORAS, DURACAO]"),
                         [[{"nome": n, "inicio": i} for n, i in INICIOS.items()], 20])

    def test_centro_de_cada_hora(self):
        for nome, e in zip(NOMES, estados(180, 480, 840, 1140, 1320), strict=True):
            with self.subTest(hora=nome):
                self.assertParada(e, nome)

    def test_inicio_meio_e_fim_da_transicao(self):
        inicio, meio, fim = estados(660, 670, 680)
        self.assertEqual((inicio["de"], inicio["para"], inicio["mistura"]),
                         ("laudes", "sexta", 0))
        self.assertEqual((meio["de"], meio["para"], meio["mistura"]),
                         ("laudes", "sexta", 0.5))
        self.assertParada(fim, "sexta")

    def test_mistura_linear(self):
        self.assertEqual([e["mistura"] for e in estados(665, 675)], [0.25, 0.75])

    def test_meia_noite(self):
        antes, zero = estados(1439, 0)
        self.assertParada(antes, "completas")
        self.assertEqual((zero["de"], zero["para"], zero["mistura"]),
                         ("completas", "matinas", 0))

    def test_minutos_fracionarios(self):
        e = estado(660 + 30 / 60)
        self.assertEqual((e["de"], e["para"], e["mistura"]), ("laudes", "sexta", 0.025))
        self.assertParada(estado(659.999), "laudes")

    def test_minutos_dao_a_volta(self):
        for fora, dentro in ((1440, 0), (1440 + 670, 670), (-1, 1439),
                             (-1440, 0), (-770, 670), (2880 + 180, 180)):
            with self.subTest(minutos=fora):
                self.assertEqual(estado(fora), estado(dentro))

    def test_um_nada_antes_da_meia_noite(self):
        # in floating point, -1e-13 + 1440 is just 1440 (yep)
        e = estado(-1e-13)
        self.assertEqual((e["para"], e["mistura"]), ("matinas", 0))

    def test_o_dia_inteiro(self):
        dia = em_gjs("Array.from({length: 1441}, (_, m) => estado(m))")
        for m, e in enumerate(dia):
            with self.subTest(minuto=m):
                self.assertEqual(set(e), {"de", "para", "mistura"})
                self.assertIn(e["de"], NOMES)
                self.assertIn(e["para"], NOMES)
                self.assertTrue(0 <= e["mistura"] <= 1)


if __name__ == "__main__":
    unittest.main()
