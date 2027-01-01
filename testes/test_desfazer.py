"""Undoing it all: what the rollback saves, what it can't delete, the panel that won't come
back and the uninstaller that stays in the home folder.
"""

import contextlib
import io
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
from unittest import mock

from gratia import sistema, terminal
from testes import test_instalar
from testes.test_instalar import (BARRA, FAMILIAS, PLASMASHELL, RAIZ, ComCasa,
                                  ErroDeTeste, PlasmaFalso, foto, sinalizar)

ZERAR = ["systemctl", "--user", "reset-failed", PLASMASHELL]
LIGAR = ["systemctl", "--user", "start", PLASMASHELL]
REINICIAR = ["systemctl", "--user", "restart", PLASMASHELL]


def quebrar_cores(_, comando):
    return comando[0] == "plasma-apply-colorscheme"


class TesteEstadoGuardado(ComCasa):
    """Undoing can't lose what the user changed after installing."""

    def guardadas(self):
        return sorted(self.guarda.glob("antes-de-desfazer-*"))

    def mudar(self):
        config = self.casa / ".config"
        (config / "gtk-3.0/bookmarks").write_text("file:///projetos\n")
        (config / "kwinrc").write_text("[Desktops]\nNumber=4\n")
        (config / "plasmashellrc").unlink()

    def conferir_guardada(self):
        pasta, = self.guardadas()
        self.assertRegex(pasta.name, r"^antes-de-desfazer-\d{8}-\d{6}$")
        self.assertEqual(stat.S_IMODE(pasta.stat().st_mode), 0o700)
        config = pasta / "arquivos/.config"
        self.assertEqual((config / "gtk-3.0/bookmarks").read_text(), "file:///projetos\n")
        self.assertEqual((config / "kwinrc").read_text(), "[Desktops]\nNumber=4\n")
        self.assertFalse((config / "plasmashellrc").exists())
        # plasmashell saves on exit, and the copy is from after that
        self.assertEqual((pasta / "arquivos" / BARRA).read_text(), "gravado ao sair\n")
        self.assertFalse((config / "outro-programa").exists())
        self.assertIn(str(pasta), self.saida.getvalue())
        self.assertIn("mudanças feitas desde a instalação foram desfeitas",
                      self.saida.getvalue())

    def test_desinstalar_guarda_as_mudancas(self):
        self.instalar()
        self.mudar()
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)
        self.conferir_guardada()

    def instalar_pela_metade(self):
        test_instalar.TesteFalha.instalar_pela_metade(self)
        for pasta in self.guardadas():  # what this attempt saved doesn't matter
            shutil.rmtree(pasta)

    def test_instalacao_que_falha_guarda_as_mudancas(self):
        self.instalar_pela_metade()
        self.mudar()
        # without what the installer itself wrote before failing
        with self.assertRaises(ErroDeTeste):
            self.instalar(falhar=lambda _, c: c[0] == "plasma-apply-lookandfeel")
        self.assertEqual(foto(self.casa), self.antes)
        self.conferir_guardada()

    def test_ordem(self):
        """With plasmashell stopped, before removing the theme and restoring."""
        self.instalar()
        passos = []

        def anotar(nome):
            original = getattr(sistema, nome)

            def espiar(*argumentos, **opcoes):
                passos.append((nome, self.plasma.barra_viva))
                return original(*argumentos, **opcoes)
            return mock.patch.object(sistema, nome, espiar)

        with anotar("_guardar_estado"), anotar("_remover_tema"), \
                anotar("restaurar"), anotar("_arquivar_backup"):
            self.desinstalar()
        self.assertEqual(passos, [("_guardar_estado", False), ("_remover_tema", False),
                                  ("restaurar", False), ("_arquivar_backup", True)])

    def test_sem_diferenca_nao_ha_o_que_guardar(self):
        (self.casa / BARRA).write_text("gravado ao sair\n")
        self.instalar()
        sistema.restaurar(self.casa)
        self.desinstalar()
        self.assertEqual(self.guardadas(), [])
        self.assertNotIn("mudanças feitas", self.saida.getvalue())

    def test_arquivo_apontado_por_link(self):
        """The restore writes to the symlink's target, so that gets saved too."""
        alvo = self.casa / "dotfiles/gtkrc"
        alvo.parent.mkdir()
        alvo.write_text("original")
        link = self.casa / ".gtkrc-2.0"
        link.symlink_to(alvo)
        antes = foto(self.casa)
        for trocar_link in (False, True):
            with self.subTest(trocar_link=trocar_link):
                self.instalar()
                alvo.write_text("editado")
                if trocar_link:
                    link.unlink()
                    link.write_text("arquivo comum")
                self.desinstalar()
                self.assertEqual(foto(self.casa), antes)
                pasta = self.guardadas()[-1]
                self.assertEqual((pasta / "alvos/.gtkrc-2.0").read_text(), "editado")
                guardado = pasta / "arquivos/.gtkrc-2.0"
                self.assertEqual(guardado.is_symlink(), not trocar_link)

    def test_nunca_apaga_nem_sobrescreve_as_anteriores(self):
        with mock.patch.object(sistema.time, "strftime",
                               side_effect=lambda f: f.replace("%Y%m%d-%H%M%S", next(horas))):
            horas = iter(["20260101-000000"] * 4 + ["20260101-000001"] * 4)
            for texto in ("primeira", "segunda"):
                self.instalar()
                (self.casa / ".config/kwinrc").write_text(texto)
                self.desinstalar()
        self.assertEqual([(p / "arquivos/.config/kwinrc").read_text()
                          for p in self.guardadas()], ["primeira", "segunda"])

    @contextlib.contextmanager
    def disco_cheio(self):
        copiar = shutil.copy2

        def trocada(origem, destino, **opcoes):
            if "antes-de-desfazer" in str(destino) and "kwinrc" in str(destino):
                raise OSError(28, "No space left on device")
            return copiar(origem, destino, **opcoes)

        with mock.patch.object(shutil, "copy2", trocada):
            yield

    def test_sem_espaco_a_remocao_para(self):
        self.instalar()
        self.mudar()
        instalado = foto(self.casa)
        with self.disco_cheio(), mock.patch.object(sistema, "restaurar") as restaurar, \
                self.assertRaisesRegex(sistema.CopiaFalhou, "No space left") as erro:
            self.desinstalar()
        restaurar.assert_not_called()
        self.assertIn("Nada foi restaurado", str(erro.exception))
        agora = foto(self.casa)
        self.assertEqual({r for r in agora if agora[r] != instalado.get(r)}, {BARRA})
        self.assertTrue(self.plasma.barra_viva)
        self.assertTrue(self.backup.exists())
        self.assertEqual(self.guardadas(), [])
        self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)
        self.conferir_guardada()

    def test_sem_espaco_a_volta_automatica_avisa_e_continua(self):
        self.instalar_pela_metade()
        self.saida.truncate(0)
        self.mudar()
        with self.disco_cheio(), self.assertRaises(ErroDeTeste):
            self.instalar(falhar=quebrar_cores)
        self.assertEqual(foto(self.casa), self.antes)
        self.assertEqual(self.guardadas(), [])
        self.assertIn("No space left", self.erros.getvalue())
        self.assertNotIn("mudanças feitas", self.saida.getvalue())

    def test_se_a_restauracao_falhar_diz_onde_esta_a_copia(self):
        self.instalar()
        self.mudar()
        with mock.patch.object(sistema, "restaurar", side_effect=OSError("x")), \
                self.assertRaises(OSError) as erro:
            self.desinstalar()
        pasta, = self.guardadas()
        self.assertIn(str(pasta), "\n".join(erro.exception.__notes__))


class ComSaidaUnica(ComCasa):
    def rodar(self, acao, **opcoes):
        """(exit code, everything that was written, in order)."""
        self.plasma = PlasmaFalso(self.casa, **opcoes)
        tudo = io.StringIO()
        with mock.patch.object(sistema, "BUILD", self.build), \
                contextlib.redirect_stdout(tudo), contextlib.redirect_stderr(tudo):
            codigo = sistema.main([acao, str(self.casa)], self.plasma)
        return codigo, tudo.getvalue()


class TesteBarraDeVolta(ComSaidaUnica):
    def conferir_aviso_no_fim(self, texto, comando):
        fim = texto.rstrip().splitlines()[-3:]
        self.assertIn("a barra não voltou", fim[0])
        self.assertEqual([linha.strip() for linha in fim[1:]],
                         [" ".join(ZERAR), " ".join(comando)])

    @staticmethod
    def quebrar_cores_e_barra(n, comando):
        if quebrar_cores(n, comando):
            raise sistema.ComandoFalhou("tema quebrado")
        return "start" in comando

    def test_mensagens_finais(self):
        for acao in ("instalar", "desinstalar"):
            with self.subTest(acao):
                codigo, texto = self.rodar(acao)
                self.assertEqual(codigo, 0)
                self.assertRegex(texto, "sair da sessão e entrar de novo")
                if acao == "instalar":
                    self.assertIn(str(self.desinstalador), texto.splitlines()[-1])

    def test_reinicio_que_falha_nao_desfaz_a_instalacao(self):
        codigo, texto = self.rodar("instalar", falhar=lambda _, c: "restart" in c)
        self.assertEqual(codigo, 1)
        self.assertIn("Gratia Plena aplicado", texto)
        self.assertIn(str(self.desinstalador), texto)
        self.conferir_aviso_no_fim(texto, REINICIAR)
        self.assertEqual(self.plasma.comandos[-4:], [ZERAR, REINICIAR] * 2)
        self.assertFalse(any("stop" in c for c in self.plasma.comandos))
        self.assertTrue((self.dados / "aurorae/themes/GratiaPlena").is_dir())
        self.assertTrue(self.backup.exists())

    def test_barra_que_nao_volta_depois_de_desinstalar(self):
        self.rodar("instalar")
        codigo, texto = self.rodar("desinstalar", falhar=lambda _, c: "start" in c)
        self.assertEqual(codigo, 1)
        self.assertEqual(foto(self.casa), self.antes)
        self.assertFalse(self.backup.exists())
        self.assertIn("Configuração idêntica ao backup", texto)
        self.assertNotIn("Para restaurar", texto)
        self.conferir_aviso_no_fim(texto, LIGAR)
        inicio = self.plasma.comandos.index(ZERAR)
        self.assertEqual(self.plasma.comandos[inicio:inicio + 4], [ZERAR, LIGAR] * 2)

    def test_segunda_tentativa_basta(self):
        for acao, verbo in (("instalar", "restart"), ("desinstalar", "start")):
            with self.subTest(acao):
                falhas = []

                def uma_vez(_, comando):
                    if verbo in comando and not falhas:
                        falhas.append(comando)
                        return True
                codigo, texto = self.rodar(acao, falhar=uma_vez)
                self.assertEqual((codigo, len(falhas)), (0, 1))
                self.assertNotIn("não voltou", texto)

    def test_reset_failed_que_falha_e_ignorado(self):
        for acao in ("instalar", "desinstalar"):
            codigo, texto = self.rodar(acao, falhar=lambda _, c: "reset-failed" in c)
            self.assertEqual(codigo, 0, acao)
            self.assertNotIn("reset-failed", texto)

    def test_volta_automatica_sem_barra(self):
        """The rest of the rollback worked, the panel is the only news."""
        codigo, texto = self.rodar("instalar", falhar=self.quebrar_cores_e_barra)
        self.assertEqual(codigo, 1)
        self.assertEqual(foto(self.casa), self.antes)
        self.assertIn("tema quebrado", texto)
        self.assertNotIn("restauração também falhou", texto)
        self.conferir_aviso_no_fim(texto, LIGAR)

    def test_restauracao_e_barra_falham(self):
        with mock.patch.object(sistema, "restaurar", side_effect=OSError("x")):
            codigo, texto = self.rodar("instalar", falhar=self.quebrar_cores_e_barra)
            self.assertEqual(codigo, 1)
            self.assertIn("restauração também falhou", texto)
            self.conferir_aviso_no_fim(texto, LIGAR)
            codigo, texto = self.rodar("desinstalar", falhar=lambda _, c: "start" in c)
        self.assertEqual(codigo, 1)
        self.conferir_aviso_no_fim(texto, LIGAR)

    def test_sinal_durante_o_reinicio(self):
        codigo, texto = self.rodar("instalar", ao_chamar=lambda c: "restart" in c and
                                   sinalizar(signal.SIGINT, signal.SIGTERM))
        self.assertEqual(codigo, 0)
        self.assertIn("Gratia Plena aplicado", texto)


class TesteSobras(ComSaidaUnica):
    """A theme file that refuses to leave can't block the restore."""

    def setUp(self):
        super().setUp()
        self.preso = self.dados / "color-schemes/GratiaPlena.colors"
        # unlock it at the end, or the temp folder can't be removed
        self.addCleanup(self.soltar)

    def prender(self):
        self.preso.parent.chmod(0o500)

    def soltar(self):
        if self.preso.parent.exists():
            self.preso.parent.chmod(0o755)

    def test_sobra_nao_impede_a_restauracao(self):
        self.rodar("instalar")
        self.prender()
        codigo, texto = self.rodar("desinstalar")
        self.assertEqual(codigo, 0)
        rel = self.preso.relative_to(self.casa).as_posix()
        depois = foto(self.casa)
        self.assertIn(rel, depois)
        del depois[rel]
        self.assertEqual(depois, self.antes)
        self.assertFalse(self.backup.exists())
        self.assertEqual(len(self.arquivados()), 1)
        aviso = texto[texto.index("Aviso:"):]
        self.assertIn(str(self.preso), aviso)
        self.assertIn(str(self.desinstalador), aviso)
        self.assertNotIn("sexta.jpg", aviso)
        self.assertTrue(self.desinstalador.is_file())

    def test_rodar_de_novo_remove_a_sobra(self):
        self.rodar("instalar")
        self.prender()
        self.rodar("desinstalar")
        codigo, texto = self.rodar("desinstalar")  # still stuck
        self.assertEqual(self.plasma.comandos, [])
        self.assertIn(str(self.preso), texto)
        self.assertTrue(self.desinstalador.is_file())
        self.soltar()
        codigo, texto = self.rodar("desinstalar")
        self.assertEqual(codigo, 0)
        self.assertEqual(self.plasma.comandos, [])  # the panel doesn't even blink
        self.assertEqual(foto(self.casa), self.antes)
        self.assertFalse((self.guarda / "instalados.json").exists())
        self.assertFalse(self.desinstalador.exists())
        self.assertEqual(self.rodar("desinstalar")[0], 1)  # nothing else to do

    def test_instalar_de_novo_reconhece_a_sobra(self):
        self.rodar("instalar")
        self.prender()
        self.rodar("desinstalar")
        self.soltar()
        self.assertEqual(self.rodar("instalar")[0], 0)
        self.assertEqual(self.rodar("desinstalar")[0], 0)
        self.assertEqual(foto(self.casa), self.antes)

    def test_pasta_sem_acesso(self):
        """Without search permission, it looks like the file doesn't exist."""
        self.rodar("instalar")
        self.preso.parent.chmod(0)
        codigo, texto = self.rodar("desinstalar")
        self.assertEqual(codigo, 0)
        self.assertIn(str(self.preso), texto)

    def test_pastas_criadas_continuam_no_registro(self):
        self.rodar("instalar")
        self.preso = self.dados / "wallpapers/GratiaPlena/sexta.jpg"
        self.prender()
        self.assertIn(str(self.preso), self.rodar("desinstalar")[1])
        self.soltar()
        self.rodar("desinstalar")
        self.assertEqual(foto(self.casa), self.antes)  # without wallpapers/

    def test_backup_perdido_nao_passa_por_sobra(self):
        """With the theme in use and no backup, we don't remove anything."""
        self.rodar("instalar")
        shutil.rmtree(self.backup)
        instalado = foto(self.casa)
        codigo, texto = self.rodar("desinstalar")
        self.assertEqual(codigo, 1)
        self.assertIn("não há backup", texto)
        self.assertEqual(foto(self.casa), instalado)

    def test_sobra_quando_nada_foi_aplicado(self):
        original = sistema._copiar_tema

        def falhar(*argumentos):
            original(*argumentos)
            self.prender()
            raise OSError("disco cheio")

        with mock.patch.object(sistema, "_copiar_tema", falhar):
            codigo, texto = self.rodar("instalar")
        self.assertEqual(codigo, 1)
        self.assertFalse(self.backup.exists())
        self.assertIn(str(self.preso), texto)
        self.assertTrue(self.desinstalador.is_file())
        self.soltar()
        self.assertEqual(self.rodar("desinstalar")[0], 0)
        self.assertEqual(foto(self.casa), self.antes)


FALSO = """#!/bin/sh
nome="${0##*/}"
echo "$nome $*" >> "$REGISTRO"
case "$nome" in
    fc-list) printf '%s' "$FAMILIAS" ;;
    busctl) echo "b false" ;;
    kwriteconfig6) echo "$*" >> "$HOME/.config/$2" ;;
    qdbus-qt6)
        case "$*" in
            *loadedEffects*) echo gratiaplena_movimento ;;
            *wallpaperPlugin*) echo '{"trocadas": [], "nossas": [], "mantidas": [1]}' ;;
        esac ;;
esac
"""


class TesteTerminalDeVolta(ComSaidaUnica):
    """Konsole and bash keep their settings outside the backup, but come back with it."""

    def setUp(self):
        super().setUp()
        (self.casa / ".config/konsolerc").write_text(
            "[Desktop Entry]\nDefaultProfile=Meu.profile\n")
        self.antes = foto(self.casa)

    def ligado(self):
        return (self.casa / terminal.GUARDADO).exists()

    def conferir_ligado(self):
        self.assertTrue(self.ligado())
        self.assertIn("GratiaPlena.profile", (self.casa / ".config/konsolerc").read_text())
        self.assertTrue((self.casa / terminal.BASHRC_D).is_file())

    def test_parar_antes_do_terminal_pode_ser_repetido(self):
        self.rodar("instalar")
        self.conferir_ligado()
        with mock.patch.object(terminal, "desligar", side_effect=ErroDeTeste), \
                self.assertRaises(ErroDeTeste):
            self.rodar("desinstalar")
        self.conferir_ligado()
        self.assertTrue(self.desinstalador.is_file())
        self.assertTrue((self.guarda / "instalados.json").is_file())
        codigo, texto = self.rodar("desinstalar")
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(foto(self.casa), self.antes)
        self.assertFalse(self.ligado())
        self.assertFalse(self.desinstalador.exists())

    def test_sinal_no_meio_do_terminal_nao_interrompe(self):
        self.rodar("instalar")
        desligar = terminal.desligar

        def sinalizado(casa):
            sinalizar(signal.SIGINT, signal.SIGTERM)
            desligar(casa)

        with mock.patch.object(terminal, "desligar", sinalizado):
            self.assertEqual(self.rodar("desinstalar")[0], 0)
        self.assertEqual(foto(self.casa), self.antes)

    def test_so_o_terminal_ficou_para_tras(self):
        """How the old version left things if it stopped between one step and the other."""
        self.rodar("instalar")
        with mock.patch.object(terminal, "desligar"):
            self.rodar("desinstalar")
        self.conferir_ligado()
        self.assertFalse((self.guarda / "instalados.json").exists())
        codigo, texto = self.rodar("desinstalar")
        self.assertEqual(codigo, 0, texto)
        self.assertEqual(self.plasma.comandos, [])  # the panel doesn't even blink
        self.assertEqual(foto(self.casa), self.antes)
        self.assertFalse(self.ligado())
        self.assertEqual(self.rodar("desinstalar")[0], 1)  # nothing else to do

    def test_sobra_com_o_terminal(self):
        self.rodar("instalar")
        preso = self.dados / "color-schemes"
        preso.chmod(0o500)
        self.addCleanup(lambda: preso.exists() and preso.chmod(0o755))
        with mock.patch.object(terminal, "desligar"):
            self.rodar("desinstalar")
        preso.chmod(0o755)
        self.assertEqual(self.rodar("desinstalar")[0], 0)
        self.assertEqual(foto(self.casa), self.antes)

    def test_remocao_recusada_nao_toca_no_terminal(self):
        self.rodar("instalar")
        recusas = {
            "cópia": mock.patch.object(sistema, "_guardar_estado", side_effect=OSError("x")),
            "barra": mock.patch.object(sistema, "_parar_barra", side_effect=sistema.BarraAberta),
            "difere": mock.patch.object(sistema, "conferir", return_value=["kwinrc"]),
        }
        (self.backup / "manifesto.json").rename(self.guarda / "manifesto")
        self.assertEqual(self.rodar("desinstalar")[0], 1)
        self.conferir_ligado()
        (self.guarda / "manifesto").rename(self.backup / "manifesto.json")
        for nome, recusa in recusas.items():
            with self.subTest(nome):
                with recusa:
                    self.assertEqual(self.rodar("desinstalar")[0], 1)
                self.conferir_ligado()

    def test_barra_que_nao_volta(self):
        """It's the only thing that failed: the terminal follows the rest, both ways."""
        codigo, texto = self.rodar("instalar", falhar=lambda _, c: "restart" in c)
        self.assertEqual(codigo, 1)
        self.assertIn("a barra não voltou", texto)
        self.conferir_ligado()
        self.assertEqual(self.rodar("desinstalar", falhar=lambda _, c: "start" in c)[0], 1)
        self.assertEqual(foto(self.casa), self.antes)

    def test_instalacao_que_falha_nao_liga(self):
        self.assertEqual(self.rodar("instalar", falhar=TesteBarraDeVolta.quebrar_cores_e_barra)[0], 1)
        self.assertEqual(foto(self.casa), self.antes)
        self.assertFalse(self.ligado())


class TesteDesinstaladorInstalado(ComCasa):
    """The rollback can't depend on the project's folder."""

    def test_sai_junto_com_o_tema(self):
        self.instalar()
        self.assertTrue(os.access(self.desinstalador, os.X_OK))
        self.assertEqual(list(self.guarda.rglob("__pycache__")), [])
        self.desinstalar()
        self.assertEqual({p.name for p in self.guarda.iterdir()},
                         {p.name for p in [*self.arquivados(),
                                           *self.guarda.glob("antes-de-desfazer-*")]})

    def test_sai_com_os_restos_de_uma_troca_interrompida(self):
        self.instalar()
        for nome in ("gratia.novo", ".gratia.gratiaplena-novo", ".gratia.gratiaplena-velho"):
            shutil.copytree(self.guarda / "gratia", self.guarda / nome)
        shutil.copyfile(self.desinstalador,
                        self.guarda / ".desinstalar.sh.gratiaplena-novo")
        self.desinstalar()
        self.assertEqual([p.name for p in self.guarda.iterdir()
                          if not p.name.startswith(("backup-", "antes-de-desfazer-"))], [])

    def test_fica_se_a_volta_falhar(self):
        self.instalar()
        with mock.patch.object(sistema, "restaurar", side_effect=OSError("x")), \
                self.assertRaises(OSError):
            self.desinstalar()
        self.assertTrue(self.desinstalador.is_file())
        self.assertTrue((self.guarda / "gratia/sistema.py").is_file())

    def test_atualizacao_troca_a_pasta_inteira(self):
        self.instalar()
        (self.guarda / "gratia/velho.py").write_text("")
        self.instalar()
        self.assertFalse((self.guarda / "gratia/velho.py").exists())

    def test_se_nao_puder_ser_copiado_nada_e_aplicado(self):
        with mock.patch.object(sistema, "_copiar_desinstalador",
                               side_effect=OSError("disco cheio")), \
                self.assertRaisesRegex(OSError, "disco cheio"):
            self.instalar()
        self.assertEqual(foto(self.casa), self.antes)
        self.assertEqual([c[0] for c in self.plasma.comandos], ["fc-list"])

    def test_que_nao_sai_so_avisa(self):
        self.instalar()
        with mock.patch.object(sistema, "_remover_desinstalador",
                               side_effect=OSError("preso")):
            self.desinstalar()
        self.assertEqual(foto(self.casa), self.antes)
        self.assertIn("preso", self.erros.getvalue())

    def test_funciona_sem_a_pasta_do_projeto(self):
        """Real processes in a fake home. The PATH only has fake commands, so nothing here reaches
        the
        real session.
        """
        projeto, outra, comandos = (self.casa.parent / nome
                                    for nome in ("projeto", "outra pasta", "comandos"))
        shutil.copytree(RAIZ / "gratia", projeto / "gratia",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(RAIZ / "uninstall.sh", projeto)
        shutil.copytree(self.build_pronto, projeto / "build")
        outra.mkdir()
        comandos.mkdir()
        for nome in ("fc-list", "systemctl", "busctl", "qdbus-qt6", "dbus-send",
                     "kwriteconfig6", "plasma-apply-lookandfeel",
                     "plasma-apply-colorscheme", "plasma-apply-desktoptheme",
                     "plasma-apply-wallpaperimage", "plasma-changeicons"):
            (comandos / nome).write_text(FALSO)
            (comandos / nome).chmod(0o755)
        for nome in ("bash", "dirname", "readlink"):
            (comandos / nome).symlink_to(shutil.which(nome))
        (comandos / "python3").symlink_to(sys.executable)
        registro = self.casa.parent / "registro.txt"
        ambiente = {"HOME": str(self.casa), "PATH": str(comandos), "PYTHONUTF8": "1",
                    "REGISTRO": str(registro), "FAMILIAS": FAMILIAS}

        def rodar(*comando, cwd):
            fim = subprocess.run(comando, cwd=cwd, env=ambiente,
                                 capture_output=True, text=True)
            self.assertEqual((fim.returncode, fim.stderr), (0, ""))
            return fim.stdout

        texto = rodar(sys.executable, "-m", "gratia.sistema", "instalar",
                      str(self.casa), cwd=projeto)
        self.assertNotEqual(foto(self.casa), self.antes)
        shutil.rmtree(projeto)
        # the command shown on screen, pasted as is into a terminal
        comando = re.search(r"Para desfazer tudo, rode:\n  (.+)\n", texto).group(1)
        registro.unlink()
        texto = rodar("/bin/sh", "-c", comando, cwd=outra)
        self.assertIn("Configuração idêntica ao backup", texto)
        self.assertEqual(foto(self.casa), self.antes)
        self.assertIn(f"systemctl --user stop {PLASMASHELL}\n", registro.read_text())
        self.assertFalse(self.desinstalador.exists())
        self.assertFalse((self.guarda / "gratia").exists())
        self.assertEqual(len(self.arquivados()), 1)
        self.assertEqual(len(list(self.guarda.glob("antes-de-desfazer-*"))), 1)
