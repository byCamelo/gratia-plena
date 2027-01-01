"""gerar.py: what it cleans up and the destinations it refuses."""

import contextlib
import io
import tempfile
import unittest
from functools import partial
from pathlib import Path
from unittest import mock

import gerar
from gratia import fonte_do_relogio, icones, paleta


class TesteDestino(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.raiz = Path(pasta.name)
        self.destino = self.raiz / "saida"

    def gerar(self, *argumentos):
        """Runs in this very process, without the font and Spotify, which may be missing."""
        sem_spotify = partial(icones.gerar, spotify=self.raiz / "nao-existe")
        with mock.patch.object(icones, "gerar", sem_spotify), \
                mock.patch.object(fonte_do_relogio, "localizar", return_value=Path("nenhuma")), \
                mock.patch.object(fonte_do_relogio, "gerar"), \
                contextlib.redirect_stderr(io.StringIO()):
            gerar.main(list(argumentos))

    def arquivos(self, pasta):
        return {p.relative_to(pasta).as_posix(): p.read_bytes()
                for p in pasta.rglob("*") if p.is_file()}

    def criar(self, rel):
        caminho = self.destino / rel
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text("antigo")
        return caminho

    def test_sobras_nossas_saem(self):
        self.gerar(str(self.destino))
        limpo = self.arquivos(self.destino)
        inode = self.destino.stat().st_ino
        for rel in ("plasma/desktoptheme/gratiaplena/widgets/antigo.svg",
                    "plasma/look-and-feel/gratiaplena/contents/antigo",
                    "aurorae/themes/GratiaPlena/antigo.svg",
                    "wallpapers/GratiaPlena/antigo.jpg",
                    "icons/GratiaPlena/apps/scalable/antigo.svg",
                    "fonts/GratiaSerif-Bold.otf"):
            self.criar(rel)
        self.gerar(str(self.destino))
        self.assertEqual(self.arquivos(self.destino), limpo)
        self.assertEqual(self.destino.stat().st_ino, inode)  # the folder is the same

    def test_lancador_antigo_sai_quando_o_spotify_falta(self):
        lancador = self.criar("applications/spotify_spotify.desktop")
        self.gerar(str(self.destino))
        self.assertFalse(lancador.exists())

    def test_destino_padrao_limpa_so_as_pastas_dos_geradores(self):
        self.destino = self.raiz / "build"
        velhos = [self.criar("fonts/OFL.txt"), self.criar("color-schemes/Velho.colors")]
        alheio = self.criar("anotacoes/meu.txt")
        solto = self.criar("solto.txt")
        with mock.patch.object(gerar, "PADRAO", self.destino):
            self.gerar()
        for velho in velhos:
            self.assertFalse(velho.exists(), velho)
        self.assertEqual((alheio.read_text(), solto.read_text()), ("antigo", "antigo"))
        self.assertTrue((self.destino / "color-schemes/GratiaPlena.colors").is_file())

    def test_recusa_destino_com_algo_alheio(self):
        """~/.local/share, for instance, has folders with the same names."""
        for rel in ("documento.txt", "icons/hicolor/index.theme",
                    "applications/meu.desktop",
                    "color-schemes/Dracula.colors", "aurorae/themes/Dracula/a.svg",
                    "fonts/Minha.otf", "wallpapers/Outro/foto.jpg",
                    "plasma/desktoptheme/gratiaplena2/a.svg"):
            with self.subTest(rel):
                self.destino = self.raiz / rel.replace("/", "-")
                alheio = self.criar(rel)
                nosso = self.criar("color-schemes/GratiaPlena.colors")
                with self.assertRaises(SystemExit) as saida:
                    self.gerar(str(self.destino))
                self.assertIn(str(alheio), saida.exception.code)
                self.assertEqual(self.arquivos(self.destino),
                                 {rel: b"antigo", nosso.relative_to(
                                     self.destino).as_posix(): b"antigo"})

    def test_recusa_pasta_alheia_vazia(self):
        (self.destino / "icons/Papirus").mkdir(parents=True)
        with self.assertRaises(SystemExit):
            self.gerar(str(self.destino))
        self.assertTrue((self.destino / "icons/Papirus").is_dir())

    def test_recusa_links(self):
        fora = self.raiz / "fora"
        (fora / "GratiaPlena").mkdir(parents=True)
        (fora / "GratiaPlena/meu.jpg").write_text("meu")
        self.destino.mkdir()
        (self.destino / "wallpapers").symlink_to(fora)
        with self.assertRaises(SystemExit):
            self.gerar(str(self.destino))
        self.assertEqual(self.arquivos(fora), {"GratiaPlena/meu.jpg": b"meu"})

    def test_link_no_destino_padrao_nao_e_seguido(self):
        fora = self.raiz / "fora"
        fora.mkdir()
        (fora / "meu.jpg").write_text("meu")
        self.destino.mkdir()
        (self.destino / "wallpapers").symlink_to(fora)
        with mock.patch.object(gerar, "PADRAO", self.destino):
            self.gerar()
        self.assertEqual(self.arquivos(fora), {"meu.jpg": b"meu"})
        self.assertFalse((self.destino / "wallpapers").is_symlink())

    def test_recusa_arquivo_no_lugar_da_pasta(self):
        self.destino.write_text("sou um arquivo")
        with self.assertRaises(SystemExit):
            self.gerar(str(self.destino))
        self.assertEqual(self.destino.read_text(), "sou um arquivo")

    def test_padrao_e_build(self):
        self.assertEqual(gerar.PADRAO, paleta.RAIZ / "build")


if __name__ == "__main__":
    unittest.main()
