"""The backup: save everything, give it back just the same and survive a power cut."""

import contextlib
import hashlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gratia import sistema

PASTAS = {".config/kdedefaults", ".config/gtk-3.0", ".config/gtk-4.0"}
AUSENTES = {".config/kcminputrc", ".config/kscreenlockerrc"}


def foto(casa):
    """Type, permissions and contents of everything at home, except the backup itself."""
    achados = {}
    for caminho in sorted(casa.rglob("*")):
        rel = caminho.relative_to(casa).as_posix()
        if rel.startswith(".local"):
            continue
        if caminho.is_symlink():
            achados[rel] = ("link", os.readlink(caminho))
        elif caminho.is_dir():
            achados[rel] = ("pasta", caminho.stat().st_mode)
        else:
            achados[rel] = ("arquivo", caminho.stat().st_mode,
                            hashlib.sha256(caminho.read_bytes()).hexdigest())
    return achados


class TesteBackup(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.casa = Path(pasta.name) / "casa com espaço"
        for rel in sistema.ARQUIVOS:
            if rel in AUSENTES:
                continue
            caminho = self.casa / rel
            if rel in PASTAS:
                (caminho / "sub pasta").mkdir(parents=True)
                (caminho / "settings.ini").write_bytes(f"{rel}\0\xff".encode())
                (caminho / "sub pasta" / "a.css").write_text(rel)
                caminho.chmod(0o700)
            else:
                caminho.parent.mkdir(parents=True, exist_ok=True)
                caminho.write_text(f"original de {rel}\n")
                caminho.chmod(0o600)
        self.backup = self.casa / ".local/share/gratiaplena/backup"

    def manifesto(self):
        return json.loads((self.backup / "manifesto.json").read_text())

    def estragar(self):
        """Messes with several items at home, like the install would."""
        (self.casa / ".config/kdeglobals").write_text("tema novo\n")
        (self.casa / ".config/kdeglobals").chmod(0o644)
        (self.casa / ".config/plasmarc").unlink()
        (self.casa / ".config/kscreenlockerrc").write_text("criado\n")
        (self.casa / ".config/gtk-3.0/novo.css").write_text("sobra\n")
        (self.casa / ".config/gtk-3.0/settings.ini").write_text("outro\n")
        shutil.rmtree(self.casa / ".config/gtk-4.0")
        (self.casa / ".config/kcminputrc").mkdir()

    def test_lista_de_arquivos(self):
        nomes = ("kdeglobals kdedefaults plasmarc plasmashellrc "
                 "plasma-org.kde.plasma.desktop-appletsrc kwinrc kcminputrc ksplashrc "
                 "kscreenlockerrc gtk-3.0 gtk-4.0 gtkrc gtkrc-2.0 "
                 "xsettingsd Trolltech.conf auroraerc breezerc systemsettingsrc").split()
        self.assertEqual(sistema.ARQUIVOS,
                         [f".config/{n}" for n in nomes] + [".gtkrc-2.0"])

    def test_manifesto(self):
        self.assertEqual(sistema.fazer_backup(self.casa), self.backup)
        manifesto = self.manifesto()
        self.assertLessEqual(set(sistema.ARQUIVOS), set(manifesto))
        self.assertIsNone(manifesto[".config/kscreenlockerrc"])
        self.assertEqual(manifesto[".config/kwinrc"],
                         hashlib.sha256(b"original de .config/kwinrc\n").hexdigest())
        self.assertIn(".config/gtk-3.0/sub pasta/a.css", manifesto)

    def test_restaura_conteudo_identico(self):
        antes = foto(self.casa)
        sistema.fazer_backup(self.casa)
        self.estragar()
        sistema.restaurar(self.casa)
        self.assertEqual(foto(self.casa), antes)
        self.assertEqual(sistema.conferir(self.casa), [])

    def test_restaurar_mantem_o_backup(self):
        antes = foto(self.casa)
        sistema.fazer_backup(self.casa)
        sistema.restaurar(self.casa)
        self.estragar()
        sistema.restaurar(self.casa)
        self.assertEqual(foto(self.casa), antes)

    def test_arquivo_criado_depois_e_removido(self):
        sistema.fazer_backup(self.casa)
        criado = self.casa / ".config/kscreenlockerrc"
        criado.write_text("x")
        sistema.restaurar(self.casa)
        self.assertFalse(criado.exists())

    def test_pasta_restaurada_sem_sobras(self):
        sistema.fazer_backup(self.casa)
        novo = self.casa / ".config/gtk-3.0/novo.css"
        novo.write_text("x")
        sistema.restaurar(self.casa)
        self.assertFalse(novo.exists())

    def test_conferir_aponta_diferencas(self):
        sistema.fazer_backup(self.casa)
        self.assertEqual(sistema.conferir(self.casa), [])
        (self.casa / ".config/kwinrc").write_text("x")
        (self.casa / ".config/plasmarc").chmod(0o644)
        (self.casa / ".config/gtk-3.0/novo").write_text("x")
        (self.casa / ".config/gtk-4.0/sub pasta/a.css").unlink()
        (self.casa / ".config/kscreenlockerrc").write_text("x")
        self.assertEqual(sistema.conferir(self.casa), [
            ".config/gtk-3.0/novo", ".config/gtk-4.0/sub pasta/a.css",
            ".config/kscreenlockerrc", ".config/kwinrc", ".config/plasmarc"])

    def test_segundo_backup_nao_sobrescreve(self):
        sistema.fazer_backup(self.casa)
        manifesto = self.manifesto()
        antes = foto(self.casa)
        self.estragar()
        self.assertEqual(sistema.fazer_backup(self.casa), self.backup)
        self.assertEqual(self.manifesto(), manifesto)
        sistema.restaurar(self.casa)
        self.assertEqual(foto(self.casa), antes)

    def test_restaurar_apaga_trocas_pela_metade(self):
        """A power cut in the middle of swapping an item that didn't exist before."""
        antes = foto(self.casa)
        sistema.fazer_backup(self.casa)
        for rel in AUSENTES:
            alvo = self.casa / rel
            for fim in ("novo", "velho"):
                alvo.with_name(f".{alvo.name}.gratiaplena-{fim}").write_text("metade")
        sistema.restaurar(self.casa)
        self.assertEqual(foto(self.casa), antes)

    def test_restaurar_sem_backup_levanta(self):
        antes = foto(self.casa)
        with self.assertRaises(sistema.SemBackup):
            sistema.restaurar(self.casa)
        with self.assertRaises(sistema.SemBackup):
            sistema.conferir(self.casa)
        self.assertEqual(foto(self.casa), antes)

    def test_backup_interrompido_e_refeito(self):
        copiar = sistema._copiar

        def falha(origem, destino):
            if origem.name == "kwinrc":
                raise OSError("disco cheio")
            copiar(origem, destino)

        with mock.patch.object(sistema, "_copiar", falha), self.assertRaises(OSError):
            sistema.fazer_backup(self.casa)
        with self.assertRaises(sistema.SemBackup):
            sistema.restaurar(self.casa)
        (self.casa / ".config/kdeglobals").write_text("depois da falha\n")
        antes = foto(self.casa)
        with contextlib.redirect_stdout(io.StringIO()) as saida:
            sistema.fazer_backup(self.casa)
        self.assertIn("backup-incompleto-", saida.getvalue())
        self.estragar()
        sistema.restaurar(self.casa)
        self.assertEqual(foto(self.casa), antes)

    def test_backup_danificado_nao_muda_nada(self):
        def apagar(a):
            (a / ".gtkrc-2.0").unlink()

        danos = {
            "conteúdo": lambda a: (a / ".gtkrc-2.0").write_text("x"),
            "arquivo sumido": apagar,
            "permissão": lambda a: (a / ".gtkrc-2.0").chmod(0o777),
            "sobra em pasta": lambda a: (a / ".config/gtk-3.0/x").write_text("x"),
            "manifesto ilegível": lambda a: (a.parent / "manifesto.json").write_text("{"),
            "modos sumidos": lambda a: (a.parent / "modos.json").unlink(),
        }
        for nome, danificar in danos.items():
            with self.subTest(nome):
                shutil.rmtree(self.backup, ignore_errors=True)
                sistema.fazer_backup(self.casa)
                danificar(self.backup / "arquivos")
                (self.casa / ".config/kdeglobals").write_text(f"novo {nome}")
                antes = foto(self.casa)
                with self.assertRaises(sistema.BackupDanificado):
                    sistema.restaurar(self.casa)
                # the install can't keep trusting it, nor write over it
                with self.assertRaises(sistema.BackupDanificado):
                    sistema.fazer_backup(self.casa)
                self.assertEqual(foto(self.casa), antes)

    def test_link_simbolico_continua_link(self):
        fora = self.casa.parent / "fora"
        fora.mkdir()
        (fora / "kdeglobals").write_text("alvo externo")
        links = {
            ".config/kdeglobals": str(fora / "kdeglobals"),
            ".config/kscreenlockerrc": "não existe",
            ".config/gtk-3.0/elo": "settings.ini",
        }
        (self.casa / ".config/kdeglobals").unlink()
        for rel, alvo in links.items():
            (self.casa / rel).symlink_to(alvo)
        sistema.fazer_backup(self.casa)
        for rel in links:
            caminho = self.casa / rel
            caminho.unlink()
            caminho.write_text("virou arquivo")
        self.assertEqual(sistema.conferir(self.casa), sorted(links))
        sistema.restaurar(self.casa)
        for rel, alvo in links.items():
            with self.subTest(rel=rel):
                self.assertEqual(os.readlink(self.casa / rel), alvo)
        self.assertEqual((fora / "kdeglobals").read_text(), "alvo externo")
        self.assertEqual(sistema.conferir(self.casa), [])

    def ligar(self, rel, alvo):
        caminho = self.casa / rel
        caminho.unlink(missing_ok=True)
        caminho.symlink_to(alvo)
        return caminho

    def test_escrita_atraves_do_link_e_desfeita(self):
        fora = self.casa.parent / "fora"
        (fora / "sub").mkdir(parents=True)
        casos = {".config/kdeglobals": fora / "kdeglobals",
                 ".config/gtk-3.0/elo.css": fora / "sub" / "gtk.css"}
        for rel, alvo in casos.items():
            alvo.write_text(f"original de {alvo.name}")
            alvo.chmod(0o640)
            self.ligar(rel, alvo)
        sistema.fazer_backup(self.casa)
        for rel in casos:
            (self.casa / rel).write_text("escrito pelo link")
            (self.casa / rel).chmod(0o600)
        self.assertEqual(sistema.conferir(self.casa), sorted(casos))
        sistema.restaurar(self.casa)
        for rel, alvo in casos.items():
            with self.subTest(rel=rel):
                self.assertEqual(os.readlink(self.casa / rel), str(alvo))
                self.assertEqual(alvo.read_text(), f"original de {alvo.name}")
                self.assertEqual(alvo.stat().st_mode & 0o777, 0o640)
        self.assertEqual(sistema.conferir(self.casa), [])

    def test_alvo_apagado_ou_trocado_por_link_e_recriado(self):
        fora = self.casa.parent / "fora"
        fora.mkdir()
        alvo, outro = fora / "alvo", fora / "outro"
        alvo.write_text("original")
        outro.write_text("de outra pessoa")
        self.ligar(".config/kwinrc", alvo)
        sistema.fazer_backup(self.casa)
        alvo.unlink()
        sistema.restaurar(self.casa)
        self.assertEqual(alvo.read_text(), "original")
        alvo.unlink()
        alvo.symlink_to(outro)
        sistema.restaurar(self.casa)
        self.assertFalse(alvo.is_symlink())
        self.assertEqual(alvo.read_text(), "original")
        self.assertEqual(outro.read_text(), "de outra pessoa")

    def test_alvo_somente_leitura(self):
        alvo = self.casa.parent / "tema.css"
        alvo.write_text("original")
        alvo.chmod(0o400)
        self.ligar(".config/gtkrc", alvo)
        sistema.fazer_backup(self.casa)
        # nobody touched it, so it isn't rewritten (like a system theme file)
        antes = alvo.stat().st_mtime_ns, alvo.stat().st_ctime_ns
        sistema.restaurar(self.casa)
        self.assertEqual((alvo.stat().st_mtime_ns, alvo.stat().st_ctime_ns), antes)
        alvo.chmod(0o600)
        alvo.write_text("mudado")
        alvo.chmod(0o400)
        sistema.restaurar(self.casa)
        self.assertEqual(alvo.read_text(), "original")
        self.assertEqual(alvo.stat().st_mode & 0o777, 0o400)

    def test_alvo_guardado_danificado(self):
        alvo = self.casa.parent / "alvo"
        alvo.write_text("original")
        self.ligar(".config/kwinrc", alvo)
        danos = {
            "cópia": lambda: (self.backup / "alvos/.config/kwinrc").write_text("x"),
            "registro": lambda: (self.backup / "alvos.json").write_text("{}"),
            "sem destino": lambda: (self.backup / "alvos.json").write_text("[1]"),
        }
        for nome, danificar in danos.items():
            with self.subTest(nome):
                shutil.rmtree(self.backup, ignore_errors=True)
                sistema.fazer_backup(self.casa)
                danificar()
                alvo.write_text(f"novo {nome}")
                with self.assertRaises(sistema.BackupDanificado):
                    sistema.restaurar(self.casa)
                self.assertEqual(alvo.read_text(), f"novo {nome}")
                alvo.write_text("original")

    def test_link_para_pasta_e_recusado(self):
        pasta = self.casa.parent / "pasta de fora"
        pasta.mkdir()
        (pasta / "b").write_text("b")
        for rel in (".config/gtk-4.0", ".config/gtk-3.0/elo"):
            with self.subTest(rel=rel):
                caminho = self.casa / rel
                if caminho.is_dir():
                    shutil.rmtree(caminho)
                caminho.symlink_to(pasta)
                antes = foto(self.casa)
                with self.assertRaises(sistema.LinkParaPasta) as erro:
                    sistema.fazer_backup(self.casa)
                self.assertIn(str(caminho), str(erro.exception))
                self.assertFalse((self.casa / ".local").exists())
                self.assertEqual(foto(self.casa), antes)
                caminho.unlink()

    def test_link_para_pasta_criado_depois_do_backup(self):
        sistema.fazer_backup(self.casa)
        self.ligar(".config/gtk-3.0/elo", self.casa.parent)
        with self.assertRaises(sistema.LinkParaPasta):
            sistema.fazer_backup(self.casa)

    def test_link_quebrado_nao_cria_o_alvo(self):
        alvo = self.casa.parent / "nunca existiu"
        self.ligar(".config/kwinrc", alvo)
        sistema.fazer_backup(self.casa)
        sistema.restaurar(self.casa)
        self.assertEqual(os.readlink(self.casa / ".config/kwinrc"), str(alvo))
        self.assertFalse(alvo.exists())
        self.assertEqual(sistema.conferir(self.casa), [])

    def test_lista_cresce_depois_do_backup(self):
        antes = foto(self.casa)
        sistema.fazer_backup(self.casa)
        self.estragar()
        (self.casa / ".config/novidade").write_text("fora do backup antigo")
        with mock.patch.object(sistema, "ARQUIVOS",
                               [*sistema.ARQUIVOS, ".config/novidade"]):
            sistema.fazer_backup(self.casa)
            sistema.restaurar(self.casa)
            self.assertEqual(sistema.conferir(self.casa), [])
        novidade = self.casa / ".config/novidade"
        self.assertEqual(novidade.read_text(), "fora do backup antigo")
        novidade.unlink()
        self.assertEqual(foto(self.casa), antes)

    def test_copia_que_falha_nao_tira_o_item_do_lugar(self):
        alvo = self.casa.parent / "alvo"
        alvo.write_text("original")
        self.ligar(".config/gtkrc", alvo)
        antes = foto(self.casa)
        sistema.fazer_backup(self.casa)
        copiar = sistema._copiar
        vivos = {".config/kwinrc": self.casa / ".config/kwinrc",
                 ".config/gtk-3.0": self.casa / ".config/gtk-3.0/settings.ini",
                 "alvos/.config/gtkrc": alvo}
        for rel, vivo in vivos.items():
            def falha(origem, destino, rel=rel):
                copiar(origem, destino)
                if origem.as_posix().endswith(rel):  # only copied part of it
                    parcial = destino / "settings.ini" if destino.is_dir() else destino
                    parcial.write_text("pela metade")
                    raise OSError("disco cheio")

            with self.subTest(rel):
                vivo.write_text("em uso")
                with mock.patch.object(sistema, "_copiar", falha), \
                        self.assertRaisesRegex(OSError, "disco cheio"):
                    sistema.restaurar(self.casa)
                self.assertEqual(vivo.read_text(), "em uso")
                self.assertEqual(set(foto(self.casa)), set(antes))  # no leftovers
                self.assertEqual(sorted(p.name for p in self.casa.parent.iterdir()),
                                 ["alvo", self.casa.name])
                sistema.restaurar(self.casa)
                self.assertEqual(foto(self.casa), antes)
                self.assertEqual(alvo.read_text(), "original")
                self.assertEqual(sistema.conferir(self.casa), [])

    def test_troca_interrompida_no_meio_pode_ser_repetida(self):
        """What's left from a shutdown between the two renames."""
        antes = foto(self.casa)
        sistema.fazer_backup(self.casa)
        pasta = self.casa / ".config/gtk-3.0"
        renomear, feitas = os.replace, []

        def falha(origem, destino):
            feitas.append(destino)
            if len(feitas) == 2:
                raise OSError("falhou a segunda troca")
            renomear(origem, destino)

        (pasta / "settings.ini").write_text("em uso")
        with mock.patch.object(os, "replace", falha), self.assertRaises(OSError):
            sistema._substituir(self.backup / "arquivos/.config/gtk-3.0", pasta)
        self.assertEqual((pasta / "settings.ini").read_text(), "em uso")
        self.assertEqual(set(foto(self.casa)), set(antes))
        sistema.restaurar(self.casa)
        self.assertEqual(foto(self.casa), antes)

    def test_alvo_que_virou_pasta_nao_e_apagado(self):
        alvo = self.casa.parent / "alvo"
        alvo.write_text("original")
        self.ligar(".config/kwinrc", alvo)
        sistema.fazer_backup(self.casa)
        alvo.unlink()
        alvo.mkdir()
        (alvo / "meu").write_text("meu")
        with self.assertRaises(OSError):
            sistema.restaurar(self.casa)
        self.assertEqual((alvo / "meu").read_text(), "meu")

    def test_pasta_somente_leitura(self):
        travada = self.casa / ".config/gtk-3.0/sub pasta"
        travada.chmod(0o500)
        self.addCleanup(travada.chmod, 0o700)
        self.addCleanup(
            lambda: (self.backup / "arquivos/.config/gtk-3.0/sub pasta").chmod(0o700))
        antes = foto(self.casa)
        sistema.fazer_backup(self.casa)
        sistema.restaurar(self.casa)
        self.assertEqual(foto(self.casa), antes)


if __name__ == "__main__":
    unittest.main()
