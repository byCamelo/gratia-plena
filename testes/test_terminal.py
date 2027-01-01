"""The terminal: colors, Konsole's profile and the prompt, in a real bash."""

import json
import lzma
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from gratia import paleta, terminal

HOJE = "MenuBar=Disabled\n\n[Desktop Entry]\nDefaultProfile=Profile 1.profile\n\n[General]\nX=1\n"


class TesteTerminal(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.casa = Path(pasta.name)
        (self.casa / ".config").mkdir()
        self.konsolerc = self.casa / ".config" / "konsolerc"
        self.estado = self.casa / ".local" / "state" / "konsolestaterc"
        self.bash = self.casa / ".bashrc.d" / "gratiaplena.sh"
        (self.casa / ".bashrc").write_text("for rc in ~/.bashrc.d/*; do . $rc; done\n")

    def test_cores_legiveis(self):
        p = paleta.carregar()
        for i, (normal, intensa) in enumerate(terminal.ANSI):
            for nome in (normal, intensa)[i == 0:]:  # "black" is background, not text
                with self.subTest(cor=nome):
                    self.assertGreaterEqual(
                        paleta.contraste(p[nome], p["obsidian"]), 4.5)

    def test_esquema_completo(self):
        terminal.gerar(paleta.carregar(), self.casa)
        texto = (self.casa / terminal.ESQUEMA).read_text(encoding="utf-8")
        for i in range(8):
            for fim in ("", "Intense", "Faint"):
                self.assertIn(f"[Color{i}{fim}]\n", texto)
        self.assertIn("Blur=true", texto)
        fundo = next(linha for linha in texto.splitlines() if linha.startswith("Wallpaper="))
        self.assertTrue(fundo.endswith(f"/.local/share/{terminal.ORACOES}"))
        self.assertTrue((self.casa / terminal.ORACOES).is_file())
        self.assertIn(f"ColorScheme={terminal.NOME}\n",
                      (self.casa / terminal.PERFIL).read_text(encoding="utf-8"))

    def test_ida_e_volta(self):
        self.konsolerc.write_text(HOJE)
        self.assertIsNone(terminal.ligar(self.casa))
        self.assertEqual(self.konsolerc.read_text(),
                         HOJE.replace("Profile 1.profile", "GratiaPlena.profile"))
        self.assertTrue(self.bash.is_file())
        terminal.ligar(self.casa)  # running it again doesn't lose what was there
        terminal.desligar(self.casa)
        self.assertEqual(self.konsolerc.read_text(), HOJE)
        self.assertFalse(self.bash.parent.exists())
        self.assertFalse(self.estado.exists())

    def test_barra_de_botoes(self):
        antes = "[MainWindow]\n1920x1080 screen: Width=994\nState=AAAA\n"
        self.estado.parent.mkdir(parents=True)
        self.estado.write_text(antes)
        terminal.ligar(self.casa)
        self.assertIn(f"State={terminal.SEM_BARRAS}\n", self.estado.read_text())
        self.assertIn("Width=994", self.estado.read_text())
        # Konsole rewrites the blob on close; if the user reopens a toolbar, it stays
        self.estado.write_text(antes.replace("AAAA", "BBBB"))
        terminal.ligar(self.casa)
        self.assertIn("State=BBBB", self.estado.read_text())
        terminal.desligar(self.casa)
        self.assertEqual(self.estado.read_text(), antes)

    def test_atualiza_de_quem_so_tinha_o_perfil(self):
        self.konsolerc.write_text(HOJE.replace("Profile 1", "GratiaPlena"))
        guardado = self.casa / terminal.GUARDADO
        guardado.parent.mkdir(parents=True)
        guardado.write_text('{"perfil": "Profile 1.profile", "havia": true}')
        terminal.ligar(self.casa)
        self.assertIn(terminal.SEM_BARRAS, self.estado.read_text())
        terminal.desligar(self.casa)
        self.assertEqual(self.konsolerc.read_text(), HOJE)

    def test_sem_konsolerc(self):
        terminal.ligar(self.casa)
        self.assertIn("DefaultProfile=GratiaPlena.profile", self.konsolerc.read_text())
        terminal.desligar(self.casa)
        self.assertFalse(self.konsolerc.exists())

    def test_escolha_posterior_fica(self):
        self.konsolerc.write_text(HOJE)
        terminal.ligar(self.casa)
        depois = HOJE.replace("Profile 1", "Outro")
        self.konsolerc.write_text(depois)
        self.bash.write_text("meu\n")
        terminal.ligar(self.casa)
        terminal.desligar(self.casa)
        self.assertEqual(self.konsolerc.read_text(), depois)
        self.assertEqual(self.bash.read_text(), "meu\n")

    def test_avisa_se_o_bashrc_nao_le_a_pasta(self):
        (self.casa / ".bashrc").write_text("")
        self.assertIn(".bashrc.d", terminal.ligar(self.casa))

    def test_prompt_apagado_nao_volta(self):
        """The file itself says so: delete it to go back to the old one."""
        (self.casa / ".bashrc").write_text("")
        terminal.ligar(self.casa)
        self.bash.unlink()
        self.assertIsNone(terminal.ligar(self.casa))  # not even the warning makes sense
        self.assertFalse(self.bash.exists())

    def test_registro_sem_a_chave_do_prompt(self):
        """The old records: whoever wrote them also put the file there, so if it's gone, it was
        deleted.
        """
        for apagado in (False, True):
            with self.subTest(apagado=apagado):
                terminal.ligar(self.casa)
                guardado = self.casa / terminal.GUARDADO
                registro = json.loads(guardado.read_text())
                del registro["prompt"]
                self.assertEqual(set(registro),
                                 {"perfil", "perfil_havia", "janela", "janela_havia"})
                guardado.write_text(json.dumps(registro))
                if apagado:
                    self.bash.unlink()
                dela = [a for a in (self.konsolerc, self.estado, self.bash) if a.exists()]
                antes = [(a.stat().st_ino, a.stat().st_mtime_ns) for a in dela]
                terminal.ligar(self.casa)
                self.assertEqual([(a.stat().st_ino, a.stat().st_mtime_ns) for a in dela], antes)
                self.assertEqual(self.bash.exists(), not apagado)
                self.assertIn("prompt", json.loads(guardado.read_text()))
                terminal.desligar(self.casa)
                self.assertFalse(self.bash.exists())

    def test_arquivos_fora_do_utf8(self):
        antes = HOJE.encode() + "Título=Olá\x85\x0c".encode("latin-1") + b"\nY=\xff\n"
        self.konsolerc.write_bytes(antes)
        (self.casa / ".bashrc").write_bytes(b"# ol\xe1\n. ~/.bashrc.d/gratiaplena.sh\n")
        self.assertIsNone(terminal.ligar(self.casa))
        self.assertEqual(self.konsolerc.read_bytes(),
                         antes.replace(b"Profile 1.profile", b"GratiaPlena.profile"))
        terminal.desligar(self.casa)
        self.assertEqual(self.konsolerc.read_bytes(), antes)

        self.konsolerc.write_bytes(antes.replace(b"Profile 1", b"Perfil \xe1"))
        terminal.ligar(self.casa)  # the saved name also comes back byte by byte
        self.bash.write_bytes(b"meu \xe1\n")
        terminal.desligar(self.casa)
        self.assertEqual(self.konsolerc.read_bytes(), antes.replace(b"Profile 1", b"Perfil \xe1"))
        self.assertEqual(self.bash.read_bytes(), b"meu \xe1\n")

    def rodar_bash(self, roteiro, pasta=None, **ambiente):
        """A real interactive bash, with prompt.sh already loaded."""
        terminal.gerar(paleta.carregar(), self.casa)
        return subprocess.run(
            ["bash", "--norc", "-i"], input=f". {self.casa / terminal.PROMPT}\n{roteiro}",
            text=True, timeout=20, capture_output=True, cwd=pasta or self.casa,
            env={"HOME": str(self.casa), "PATH": "/usr/bin", "LANG": "C.UTF-8",
                 "TERM": "xterm-256color", "HISTFILE": "/dev/null", **ambiente})

    def bash_i(self, *linhas, pasta=None, **ambiente):
        """Runs lines in the interactive bash and returns the prompt after each one."""
        fim = self.rodar_bash("".join(
            f"{linha}\n_gp_prompt; printf '<<%s>>' \"${{PS1@P}}\"\n" for linha in linhas),
            pasta, **ambiente)
        return [re.sub(r"\x1b\[[0-9;]*m|[\x01\x02]", "", p).strip("\n")
                for p in re.findall(r"<<(.*?)>>", fim.stdout, re.S)]

    def repositorio(self, *config):
        """A repo with one changed file and the requested config."""
        repo = self.casa / "r"
        git = ["git", "-C", str(repo), "-c", "user.name=x", "-c", "user.email=x@x"]
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
        (repo / "a").write_text("1")
        subprocess.run([*git, "add", "."], check=True)
        subprocess.run([*git, "commit", "-qm", "um"], check=True)
        (repo / "a").write_text("2")
        with (repo / ".git/config").open("a") as arquivo:
            arquivo.write("".join(config))
        return repo

    def test_prompt(self):
        certo, errado = self.bash_i("true", "(exit 3)")
        self.assertRegex(certo, r"^\S+@\S+  ~\n✦ $")
        self.assertRegex(errado, r"^\S+@\S+  ~  ✕ 3\n✦ $")

    def test_prompt_no_git(self):
        prompt, = self.bash_i("true", pasta=self.repositorio())
        self.assertRegex(prompt, "^\\S+@\\S+  ~/r  \ue0a0 main ●1\n✦ $")

    def test_configuracao_do_repositorio_nao_roda_nada(self):
        """Entering a folder can't execute whatever its .git/config says."""
        armadilha = self.casa / "armadilha"
        armadilha.write_text(f"#!/bin/sh\necho $0 $* >> {self.casa}/invadiu\n")
        armadilha.chmod(0o755)
        ganchos = self.casa / "ganchos"
        ganchos.mkdir()
        (ganchos / "post-index-change").symlink_to(armadilha)
        incluido = self.casa / "incluido"
        incluido.write_text(f'[filter "x"]\n\tclean = {armadilha}\n')
        casos = {
            "fsmonitor": f"[core]\n\tfsmonitor = {armadilha}\n",
            "ganchos": f"[core]\n\thooksPath = {ganchos}\n",
            "clean": f'[filter "x"]\n\tclean = {armadilha}\n',
            "process": f'[filter "x"]\n\tprocess = {armadilha}\n\trequired = true\n',
            "incluído": f"[include]\n\tpath = {incluido}\n",
        }
        for nome, config in casos.items():
            with self.subTest(nome):
                shutil.rmtree(self.casa / "r", ignore_errors=True)
                (self.casa / "invadiu").unlink(missing_ok=True)
                repo = self.repositorio(config)
                (repo / ".git/info/attributes").write_text("* filter=x\n")
                # same size, other date: git has to read the contents
                (repo / "a").write_text("1")
                os.utime(repo / "a", (1, 1))
                prompt, = self.bash_i("true", pasta=repo)
                self.assertIn("\ue0a0 main", prompt)
                self.assertFalse((self.casa / "invadiu").exists())

    def test_objeto_que_falta_nao_e_buscado(self):
        """In a partial clone, git would fetch by itself, with the command the remote gives."""
        armadilha = self.casa / "armadilha"
        armadilha.write_text(f"#!/bin/sh\ntouch {self.casa}/invadiu\n")
        armadilha.chmod(0o755)
        repo = self.repositorio(
            "[extensions]\n\tpartialClone = origin\n",
            f'[remote "origin"]\n\turl = {self.casa}/r\n\tpromisor = true\n'
            f"\tuploadpack = {armadilha}\n")
        arvore = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD^{tree}"],
                                capture_output=True, text=True, check=True).stdout.strip()
        (repo / ".git/objects" / arvore[:2] / arvore[2:]).unlink()
        prompt, = self.bash_i("true", pasta=repo)
        self.assertIn("\ue0a0 main", prompt)
        self.assertFalse((self.casa / "invadiu").exists())

    def test_submodulo_nao_roda_nada(self):
        repo = self.repositorio()
        dentro = repo / "sub"
        shutil.copytree(repo, self.casa / "copia")
        shutil.move(self.casa / "copia", dentro)
        git = ["git", "-C", str(repo), "-c", "user.name=x", "-c", "user.email=x@x"]
        subprocess.run([*git, "add", "sub"], check=True, stderr=subprocess.DEVNULL)
        subprocess.run([*git, "commit", "-qm", "sub"], check=True)
        with (dentro / ".git/config").open("a") as config:
            config.write(f'[filter "x"]\n\tclean = touch {self.casa}/invadiu; cat\n')
        (dentro / ".git/info/attributes").write_text("* filter=x\n")
        (dentro / "a").write_text("1")
        os.utime(dentro / "a", (1, 1))
        prompt, = self.bash_i("true", pasta=repo)
        self.assertIn("\ue0a0 main", prompt)
        self.assertFalse((self.casa / "invadiu").exists())

    def test_ramo_malicioso_nao_e_executado(self):
        repo = self.casa / "r"
        subprocess.run(["git", "init", "-q", "-b", "a$(touch${IFS}invadiu)`id`", str(repo)],
                       check=True)
        prompt, = self.bash_i("true", pasta=repo)
        self.assertIn("a$(touch${IFS}invadiu)`id`", prompt)
        self.assertFalse((repo / "invadiu").exists())

    def test_venv_malicioso_nao_e_executado(self):
        venv = self.casa / "v$(touch${IFS}invadiu)`id`"
        prompt, = self.bash_i(f"VIRTUAL_ENV='{venv}'")
        self.assertIn("(v$(touch${IFS}invadiu)`id`)", prompt)
        self.assertFalse((self.casa / "invadiu").exists())

    def test_modos_estritos_do_bash(self):
        """With set -u or set -e, the prompt stays whole and the terminal doesn't close."""
        for onde, git in ((None, ""), (self.repositorio(), "  \ue0a0 main ●1")):
            for modo in ("set -u", "set -e", "set -eu"):
                with self.subTest(modo=modo, git=bool(git)):
                    # bash prints PS0 and PS1 by itself; the script only reads the state.
                    fim = self.rodar_bash(
                        f"{modo}\n. {self.casa / terminal.PROMPT}\n"
                        "false && true\n"
                        "printf '<%s>' \"$?\" \"$_gp_mostra_marcas\" vivo\n"
                        "printf '<<%s>>' \"${PS1@P}\"\n", onde)
                    self.assertNotIn("unbound", fim.stderr)
                    self.assertIn("<1><" + (" ●1" if git else "") + "><vivo>", fim.stdout)
                    prompt = re.sub(r"\x1b\[[0-9;]*m|[\x01\x02]", "",
                                    re.search(r"<<(.*?)>>", fim.stdout, re.S)[1])
                    self.assertRegex(prompt, "^\\n\\S+@\\S+  ~\\S*" + git + "\\n✦ $")

    def ave(self, colunas=80, qual="", **ambiente):
        fim = self.rodar_bash(f"COLUMNS={colunas}; echo '<<'; ave {qual}; echo '>>'\n", **ambiente)
        texto = re.search(r"<<\n(.*?)>>", fim.stdout, re.S)[1]
        return [linha.strip() for linha in re.sub(r"\x1b\[[0-9;]*m", "", texto).split("\n") if linha]

    def biblias(self):
        return {a.stem: dict(linha.split("\t") for linha in lzma.decompress(a.read_bytes())
                             .decode().splitlines())
                for a in (paleta.RAIZ / "tema" / "terminal" / "biblia").iterdir()}

    def test_biblia_inteira(self):
        biblias = self.biblias()
        self.assertEqual(set(biblias), {"pt", "en", "es", "fr", "de", "la"})
        for lingua, versos in biblias.items():
            with self.subTest(lingua=lingua):
                livros = {re.sub(r" \d+[:,]\d+$", "", onde) for onde in versos}
                # the Protestant translations have 66 books, and Menge keeps the others apart
                self.assertEqual(len(livros), 66 if lingua in ("pt", "es") else 73)
                self.assertGreater(len(versos), 31000)
                for onde, texto in versos.items():
                    self.assertRegex(texto, r"^[^\[\]{}<>*#\"«»\t]{5,530}$", onde)
        self.assertEqual(biblias["la"]["Lucas 1,28"][:12], "Et ingressus")
        self.assertIn("full of grace", biblias["en"]["Luke 1:28"])
        self.assertEqual(biblias["es"]["Génesis 1,1"], "En el principio crió Dios los cielos y la tierra.")

    def test_ave(self):
        """A whole verse, in the language of the wallpaper, or the system's, or Latin."""
        versos = self.biblias()
        terminal.gerar(paleta.carregar(), self.casa / ".local" / "share")
        escolha = self.casa / ".config" / "plasma-org.kde.plasma.desktop-appletsrc"
        for lingua, ambiente, escolhida in (("fr", {"LANG": "fr_FR.UTF-8"}, ""), ("la", {"LANG": "ja_JP.UTF-8"}, ""),
                                            ("pt", {"LANG": "en_US.UTF-8"}, "pt"),
                                            ("la", {"LANG": "C.UTF-8"}, "../x")):
            with self.subTest(lingua=lingua, escolhida=escolhida):
                escolha.write_text(f"[a]\nLinguaDoEvangelho={escolhida}\n" if escolhida else "[a]\n")
                saudacao, *verso, onde = self.ave(50, **ambiente)
                self.assertIn("gratia plena", saudacao)
                self.assertEqual(" ".join(verso), versos[lingua][onde])
                self.assertLessEqual(max(map(len, verso)), 42)

    def test_ave_na_lingua_pedida(self):
        terminal.gerar(paleta.carregar(), self.casa / ".local" / "share")
        versos = self.biblias()
        for pedida, vem in (("de", "de"), ("../../x", "la")):
            self.assertIn(self.ave(qual=pedida, LANG="pt_BR.UTF-8")[-1], versos[vem])

    def test_ave_sem_os_versiculos(self):
        self.assertEqual(len(self.ave()), 1)

    def test_less_usa_a_tela_alternativa(self):
        """With X, the mouse wheel stops scrolling inside man and git."""
        self.assertIn("<-FR>", self.rodar_bash("printf '<%s>' \"$LESS\"\n").stdout)
        self.assertIn("<-S>", self.rodar_bash("printf '<%s>' \"$LESS\"\n", LESS="-S").stdout)


if __name__ == "__main__":
    unittest.main()
