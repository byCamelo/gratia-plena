"""The login screen: what goes in the theme, and login.sh on a made-up system."""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from gratia import login, paleta

UNIDADES = "usr/lib/systemd/system"
LIGACAO = "etc/systemd/system/display-manager.service"


class TesteTema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pasta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(pasta.cleanup)
        cls.tema = login.gerar(paleta.carregar(), Path(pasta.name))
        cls.qml = (cls.tema / "Main.qml").read_text(encoding="utf-8")

    def test_so_usa_o_que_vem_com_o_qt(self):
        # A Plasma update can't be allowed to break the door to the system.
        modulos = re.findall(r"^import ([A-Z]\w*(?:\.\w+)*)", self.qml, re.M)
        self.assertEqual(modulos, ["QtQuick", "QtQuick.Effects"])

    def test_tudo_que_ele_abre_esta_na_pasta(self):
        nomes = set(re.findall(r'"([\w-]+\.(?:js|webp|png|svg|ttf))"', self.qml))
        nomes |= {f"{i}.svg" for i in re.findall(r'icone: "(\w+)"', self.qml)}
        self.assertGreater(len(nomes), 7)
        for nome in nomes:
            self.assertTrue((self.tema / nome).is_file(), nome)
        self.assertNotIn("file:/", self.qml)
        self.assertNotIn("/home", self.qml)

    def test_cores_e_textos_existem(self):
        cores = (self.tema / "cores.js").read_text(encoding="utf-8")
        for cor in set(re.findall(r"Cores\.(\w+)", self.qml)):
            self.assertIn(f"var {cor} = ", cores)
        textos = (self.tema / "textos.js").read_text(encoding="utf-8")
        for texto in set(re.findall(r"dizer\.(\w+)", self.qml)):
            self.assertEqual(len(re.findall(rf"\b{texto}: ", textos)), 2, texto)
        horas = (self.tema / "horas_canonicas.js").read_text(encoding="utf-8")
        for hora in re.findall(r'nome: "(\w+)"', horas):
            self.assertRegex(textos, rf"\b{hora}: \{{ verso: ")

    def test_o_sddm_reconhece(self):
        dados = (self.tema / "metadata.desktop").read_text(encoding="utf-8")
        self.assertIn("QtVersion=6\n", dados)  # without this it looks for the Qt 5 greeter
        self.assertIn("MainScript=Main.qml\n", dados)
        self.assertTrue((self.tema / "theme.conf").is_file())


@unittest.skipUnless(shutil.which("systemctl"), "sem systemd")
class TesteInstalador(unittest.TestCase):
    """A fake root, a fake sudo, and the real systemctl working on that root."""

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        base = Path(pasta.name)
        self.raiz, self.projeto, self.bin = base / "raiz", base / "projeto", base / "bin"
        for p in (self.raiz / UNIDADES, self.raiz / LIGACAO, self.projeto, self.bin):
            (p.parent if p.name.startswith("display") else p).mkdir(parents=True, exist_ok=True)
        for nome in ("gdm", "sddm", "outro"):
            (self.raiz / UNIDADES / f"{nome}.service").write_text(
                "[Service]\nExecStart=/bin/true\n[Install]\nAlias=display-manager.service\n")
        (self.raiz / LIGACAO).symlink_to(f"/{UNIDADES}/gdm.service")
        shutil.copy(paleta.RAIZ / "login.sh", self.projeto)
        (self.projeto / "gratia").mkdir()
        (self.projeto / "gratia" / "login.py").write_text(
            "from pathlib import Path\np = Path('build-login/gratiaplena')\n"
            "p.mkdir(parents=True, exist_ok=True)\n(p / 'Main.qml').write_text('novo')\n")
        systemctl = shutil.which("systemctl")
        self.comando("sudo", 'exec "$@"')
        self.comando("rpm", "exit 0")
        self.comando("dnf", "exit 1")
        self.comando("restorecon", "exit 0")
        self.comando("systemctl", f'[ "$1" = daemon-reload ] || exec {systemctl} '
                                  f'--root="{self.raiz}" "$@"')

    def comando(self, nome, corpo):
        (self.bin / nome).write_text(f"#!/bin/bash\n{corpo}\n")
        (self.bin / nome).chmod(0o755)

    def rodar(self, *argumentos):
        return subprocess.run(
            ["bash", str(self.projeto / "login.sh"), *argumentos], capture_output=True, text=True,
            timeout=30, env={"PATH": f"{self.bin}:{os.environ['PATH']}", "LC_ALL": "C",
                             "HOME": str(self.projeto), "GRATIA_RAIZ": str(self.raiz)})

    def em_uso(self):
        return Path(os.readlink(self.raiz / LIGACAO)).name

    def retrato(self):
        return sorted((p.relative_to(self.raiz).as_posix(), os.readlink(p) if p.is_symlink() else "")
                      for p in self.raiz.rglob("*") if p.is_symlink() or p.is_file())

    def test_instala_e_desfaz(self):
        antes = self.retrato()
        fim = self.rodar()
        self.assertEqual(fim.returncode, 0, fim.stderr)
        self.assertEqual(self.em_uso(), "sddm.service")
        tema = self.raiz / "usr/share/sddm/themes/gratiaplena"
        self.assertEqual((tema / "Main.qml").read_text(), "novo")
        self.assertEqual(oct((tema / "Main.qml").stat().st_mode & 0o777), "0o644")
        self.assertIn("Current=gratiaplena",
                      (self.raiz / "etc/sddm.conf.d/gratiaplena.conf").read_text())
        # If SDDM can't start, the old one opens.
        self.assertIn("OnFailure=gdm.service", (
            self.raiz / "etc/systemd/system/sddm.service.d/gratiaplena.conf").read_text())
        fim = self.rodar("undo")
        self.assertEqual(fim.returncode, 0, fim.stderr)
        self.assertEqual(self.em_uso(), "gdm.service")
        self.assertEqual(self.retrato(), antes)

    def test_instalar_de_novo_nao_esquece_a_tela_antiga(self):
        self.assertEqual(self.rodar().returncode, 0)
        self.assertEqual(self.rodar().returncode, 0)
        self.assertEqual(self.rodar("undo").returncode, 0)
        self.assertEqual(self.em_uso(), "gdm.service")

    def test_quem_ja_usava_sddm_continua_nele(self):
        (self.raiz / LIGACAO).unlink()
        (self.raiz / LIGACAO).symlink_to(f"/{UNIDADES}/sddm.service")
        self.assertEqual(self.rodar().returncode, 0)
        self.assertFalse((self.raiz / "etc/systemd/system/sddm.service.d/gratiaplena.conf").exists())
        self.assertEqual(self.rodar("undo").returncode, 0)
        self.assertEqual(self.em_uso(), "sddm.service")

    def test_na_duvida_nao_mexe(self):
        for estrago in ("sem tela", "sem pacote", "undo sem instalar"):
            with self.subTest(estrago):
                if estrago == "sem tela":
                    (self.raiz / LIGACAO).unlink()
                if estrago == "sem pacote":
                    (self.raiz / LIGACAO).symlink_to(f"/{UNIDADES}/gdm.service")
                    self.comando("rpm", "exit 1")
                antes = self.retrato()
                self.assertNotEqual(self.rodar(*(["undo"] if "undo" in estrago else [])).returncode, 0)
                self.assertEqual(self.retrato(), antes)


if __name__ == "__main__":
    unittest.main()
