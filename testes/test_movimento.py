"""The animations: runs main.js in gjs, with a fake KWin that has its own clock."""

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import gerar
from gratia import movimento, paleta
from testes.casa_temporaria import RAIZ

# Mimics what the effect uses from KWin 6.8.4: signals, window ownership and animations that
# move with the clock. Curves are replaced by a straight line; only their names matter. Like
# in KWin, animationTime never gives less than 1 ms, and an animation that went through
# redirect only ends at the origin: if it reaches the target, it gets stuck there.
KWIN_FALSO = """
const FATOR = %(fator)s;
let agora = 0, serie = 0;
const vivas = [], pedidas = [], tempos = [];
const Sinal = () => {
    const ouvintes = [];
    return {connect: f => { ouvintes.push(f); }, emitir: (...a) => ouvintes.forEach(f => f(...a))};
};
const Effect = {Opacity: "opacidade", Scale: "escala", Translation: "translacao",
    Size: "tamanho", CrossFadePrevious: "fusao", Forward: "ida", Backward: "volta",
    WindowAddedGrabRole: "abrir", WindowClosedGrabRole: "fechar",
    WindowForceBlurRole: "desfoque", WindowForceBackgroundContrastRole: "contraste"};
const QEasingCurve = new Proxy({}, {get: (_, nome) => nome});
const effects = {hasActiveFullScreenEffect: false, stackingOrder: [],
    windowAdded: Sinal(), windowClosed: Sinal(), windowDataChanged: Sinal()};
const animationTime = ms => { tempos.push(ms); return Math.max(1, ms * FATOR); };
const NEUTRO = {opacidade: 1, escala: 1, translacao: [0, 0], fusao: 1};
const lista = v => typeof v === "object" ? [v.value1, v.value2] : v;
const entre = (a, b, t) => Math.round((a + (b - a) * t) * 1e6) / 1e6;
const misturar = (a, b, t) => Array.isArray(a) ? a.map((x, i) => entre(x, b[i], t)) : entre(a, b, t);
const andamento = a => {
    const t = Math.min(1, (agora - a.inicio) / a.duracao);
    return a.sentido === "volta" ? 1 - t : t;
};
const valor = a => misturar(a.de, a.para, andamento(a));
const ids = v => [].concat(v);
const achar = id => vivas.find(a => a.id === id);
function animate(pedido) {
    const partes = pedido.animations || [pedido];
    const criadas = partes.map(p => {
        const duracao = p.duration ?? pedido.duration, curva = p.curve ?? pedido.curve;
        if (!(duracao > 0)) throw new Error("animação sem duração");
        const neutro = p.type === "tamanho"
            ? [pedido.window.geometry.width, pedido.window.geometry.height] : NEUTRO[p.type];
        const a = {id: ++serie, janela: pedido.window, tipo: p.type, duracao, curva,
            de: p.from === undefined ? neutro : lista(p.from),
            para: p.to === undefined ? neutro : lista(p.to),
            inicio: agora, sentido: "ida", terminaEm: "ida", manter: pedido.keepAlive !== false};
        vivas.push(a);
        pedidas.push({janela: a.janela.nome, tipo: a.tipo, duracao, curva, de: a.de, para: a.para});
        return a.id;
    });
    return pedido.animations ? criadas : criadas[0];
}
function cancel(v) {
    const achadas = ids(v).map(achar).filter(a => a);
    achadas.forEach(a => vivas.splice(vivas.indexOf(a), 1));
    return achadas.length > 0;
}
const retarget = (v, alvo, duracao) => ids(v).map(achar).map(a => {
    if (!a) return false;
    Object.assign(a, {de: valor(a), para: lista(alvo), inicio: agora, duracao, sentido: "ida"});
    return true;
}).every(ok => ok);
const redirect = (v, sentido) => ids(v).map(achar).map(a => {
    if (!a) return false;
    if (a.sentido !== sentido) {
        a.inicio = agora - Math.max(0, a.duracao - (agora - a.inicio));
        a.sentido = sentido;
    }
    a.terminaEm = "volta";
    return true;
}).every(ok => ok);
const effect = {animationEnded: Sinal(), configChanged: Sinal(),
    isGrabbed: (j, papel) => (j.dados[papel] ?? null) !== null && j.dados[papel] !== "nos",
    grab: (j, papel) => {
        if (effect.isGrabbed(j, papel)) return false;
        j.setData(papel, "nos");
        return true;
    }};
function andar(ms) {
    agora += ms;
    vivas.filter(a => a.sentido === a.terminaEm && agora - a.inicio >= a.duracao).forEach(a => {
        cancel(a.id);
        effect.animationEnded.emitir(a.janela, a.id);
    });
}
function janela(opcoes = {}) {
    const j = Object.assign({nome: "janela", windowClass: "app org.app", managed: true,
        visible: true, onCurrentDesktop: true, minimized: false,
        geometry: {x: 100, y: 100, width: 800, height: 600},
        iconGeometry: {x: 500, y: 1040, width: 40, height: 40}, dados: {},
        setData(papel, v) { j.dados[papel] = v; effects.windowDataChanged.emitir(j, papel); },
        minimizedChanged: Sinal(), windowFrameGeometryChanged: Sinal(),
        windowMaximizedStateChanged: Sinal(), windowMaximizedStateAboutToChange: Sinal()}, opcoes);
    return j;
}
const normal = o => janela(Object.assign({normalWindow: true, hasDecoration: true}, o));
const menu = o => janela(Object.assign({popupWindow: true}, o));
const abrir = j => { effects.windowAdded.emitir(j); return j; };
const fechar = j => { effects.windowClosed.emitir(j); return j; };
function minimizar(j, sim) { j.minimized = sim; j.visible = !sim; j.minimizedChanged.emitir(); }
function mudarTamanho(j, geometria) {
    const antiga = j.geometry;
    j.geometry = geometria;
    j.windowFrameGeometryChanged.emitir(j, antiga);
}
const CHEIA = {x: 0, y: 0, width: 1920, height: 1080};
function maximizar(j) {
    j.windowMaximizedStateAboutToChange.emitir(j, true, true);
    mudarTamanho(j, CHEIA);
    j.windowMaximizedStateChanged.emitir(j, true, true);
}
// O que se vê da janela agora: sem animação, tudo neutro.
const ver = j => Object.assign({}, NEUTRO, Object.fromEntries(
    vivas.filter(a => a.janela === j).map(a => [a.tipo, valor(a)])));
const sobras = j => Object.entries(j.dados)
    .filter(([papel, v]) => (papel === "desfoque" || papel === "contraste") && v !== null).length;
"""

# movement -> (duration, curve, {property: (from, to)})
TABELA = {
    "menu abre": (180, "OutQuint", {"opacidade": (0, 1), "translacao": ([0, 10], [0, 0])}),
    "menu fecha": (120, "OutCubic", {"opacidade": (1, 0)}),
    "janela abre": (240, "OutQuint", {"opacidade": (0, 1), "escala": (0.96, 1)}),
    "janela fecha": (160, "InOutCubic", {"opacidade": (1, 0), "escala": (1, 0.98)}),
    "minimiza": (280, "InOutCubic", {
        "tamanho": ([800, 600], [40, 40]), "translacao": ([0, 0], [20, 660]),
        "opacidade": (1, 0)}),
    "restaura": (280, "InOutCubic", {
        "tamanho": ([40, 40], [800, 600]), "translacao": ([20, 660], [0, 0]),
        "opacidade": (0, 1)}),
    "maximiza": (260, "OutQuint", {
        "tamanho": ([800, 600], [1920, 1080]), "translacao": ([-460, -140], [0, 0]),
        "fusao": (0, 1)}),
}
ACOES = {
    "menu abre": "abrir(menu())",
    "menu fecha": "fechar(menu())",
    "janela abre": "abrir(normal())",
    "janela fecha": "fechar(normal())",
    "minimiza": "minimizar(j, true)",
    "restaura": "j.minimized = true; minimizar(j, false)",
    "maximiza": "maximizar(j)",
}


class TestePacote(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.destino = Path(pasta.name)

    def test_pacote_valido(self):
        pacote = movimento.gerar(paleta.carregar(), self.destino)
        self.assertEqual(pacote, self.destino / "kwin/effects/gratiaplena_movimento")
        dados = json.loads((pacote / "metadata.json").read_text(encoding="utf-8"))
        self.assertEqual(dados["KPackageStructure"], "KWin/Effect")
        self.assertEqual(dados["X-Plasma-API"], "javascript")
        self.assertEqual(dados["KPlugin"]["Id"], pacote.name)
        self.assertTrue((pacote / "contents/code/main.js").is_file())

    def test_gerar_de_novo_nao_deixa_sobras(self):
        pacote = movimento.gerar(paleta.carregar(), self.destino)
        (pacote / "antigo.js").write_text("x")
        movimento.gerar(paleta.carregar(), self.destino)
        self.assertFalse((pacote / "antigo.js").exists())

    def test_gerar_py_conhece_a_pasta(self):
        self.assertIn("kwin", gerar.PASTAS)
        self.assertTrue(gerar._nosso(Path(movimento.PACOTE, "metadata.json"), False))
        self.assertFalse(gerar._nosso(Path("kwin/effects/outro"), True))
        self.assertFalse(gerar._nosso(Path("kwin/scripts"), True))

    def test_config_troca_os_efeitos(self):
        config = {(a, *g, c): v for a, g, c, v in movimento.CONFIG}
        self.assertEqual(len(config), len(movimento.CONFIG))
        self.assertEqual(config["kdeglobals", "KDE", "AnimationDurationFactor"], "1.25")
        plugins = {c[2]: v for c, v in config.items() if c[:2] == ("kwinrc", "Plugins")}
        self.assertEqual(plugins, {"gratiaplena_movimentoEnabled": "true",
                                   "fadingpopupsEnabled": "false", "scaleEnabled": "false",
                                   "squashEnabled": "false", "maximizeEnabled": "false"})

    def test_barra_e_calendario_continuam_com_o_kwin(self):
        """slidingpopups stays on; only its opening time changes."""
        tempos = {c: int(v) for a, g, c, v in movimento.CONFIG
                  if (a, g) == ("kwinrc", ["Effect-slidingpopups"])}
        self.assertEqual(set(tempos), {"SlideInTime"})
        self.assertGreater(tempos["SlideInTime"], 200)  # KWin's default, both ways


@unittest.skipUnless(shutil.which("gjs"), "sem gjs para executar o script")
class TesteEfeito(unittest.TestCase):
    CODIGO = (RAIZ / "tema/movimento/contents/code/main.js").read_text(encoding="utf-8") \
        if (RAIZ / "tema/movimento/contents/code/main.js").exists() else ""

    def rodar(self, roteiro, fator=1):
        """Turns on the effect, with window j already open, and returns what the script put in r."""
        self.assertTrue(self.CODIGO, "falta o main.js")
        texto = (KWIN_FALSO % {"fator": fator}
                 + "const r = {}; const j = normal(); effects.stackingOrder.push(j);\n"
                 + f"(() => {{ {self.CODIGO}\n }})();\n{roteiro}\nprint(JSON.stringify(r));")
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta, "teste.js")
            arquivo.write_text(texto, encoding="utf-8")
            fim = subprocess.run(["gjs", str(arquivo)], capture_output=True, text=True)
        self.assertEqual((fim.returncode, fim.stderr), (0, ""))
        return json.loads(fim.stdout)

    def assertNeutro(self, visto):
        self.assertEqual((visto["opacidade"], visto["escala"], visto["translacao"]),
                         (1, 1, [0, 0]))

    def test_duracoes_e_curvas(self):
        for nome, (duracao, curva, partes) in TABELA.items():
            with self.subTest(nome):
                pedidas = self.rodar(f"{ACOES[nome]}; r.p = pedidas;")["p"]
                self.assertEqual({p["tipo"]: (p["de"], p["para"]) for p in pedidas}, partes)
                self.assertEqual({(p["duracao"], p["curva"]) for p in pedidas},
                                 {(duracao, curva)})

    def test_usa_animationTime(self):
        for nome, (duracao, _, _) in TABELA.items():
            with self.subTest(nome):
                r = self.rodar(f"{ACOES[nome]}; r.t = tempos; r.d = pedidas.map(p => p.duracao);",
                               fator=2)
                self.assertEqual(set(r["t"]), {duracao})
                self.assertEqual(set(r["d"]), {duracao * 2})

    def test_fator_zero_nao_quebra(self):
        for nome, acao in ACOES.items():
            with self.subTest(nome):
                r = self.rodar(f"{acao}; andar(1); r.n = vivas.length; r.v = ver(j);"
                               "r.s = sobras(j);", fator=0)
                self.assertEqual((r["n"], r["s"]), (0, 0))
                self.assertNeutro(r["v"])

    def test_termina_inteira_e_sem_sobras(self):
        """At the end of each movement the open window is opaque, at the right size and place."""
        for acao in ("abrir(j)", "minimizar(j, true); andar(999); minimizar(j, false)",
                     "maximizar(j)", "abrir(j); maximizar(j)",
                     "abrir(j); andar(50); minimizar(j, true); andar(50); minimizar(j, false)"):
            with self.subTest(acao):
                r = self.rodar(f"{acao}; andar(1000); r.v = ver(j); r.n = vivas.length;"
                               " r.s = sobras(j);")
                self.assertNeutro(r["v"])
                self.assertEqual((r["n"], r["s"]), (0, 0))

    def test_nao_anima_bloqueio_nem_area_de_trabalho(self):
        casos = {
            "bloqueio": '{lockScreen: true, managed: false}',
            "bloqueio pela classe": '{popupWindow: true, '
                                    'windowClass: "kscreenlocker_greet kscreenlocker_greet"}',
            "saída": '{normalWindow: true, windowClass: '
                     '"ksmserver-logout-greeter ksmserver-logout-greeter"}',
            "abertura": '{splash: true, windowClass: "ksplashqml ksplashqml"}',
            "área de trabalho": '{desktopWindow: true, windowClass: "plasmashell plasmashell"}',
            "barra": '{dock: true, windowClass: "plasmashell plasmashell"}',
            "recorte do Spectacle": '{normalWindow: true, tag: "region-editor", '
                                    'windowClass: "spectacle org.kde.spectacle"}',
            "lista do Firefox": '{managed: false, utility: true}',
            "fora de vista": '{normalWindow: true, visible: false}',
            "menu fora de vista": '{popupWindow: true, visible: false}',
        }
        for nome, opcoes in casos.items():
            with self.subTest(nome):
                r = self.rodar(f"const x = janela({opcoes}); abrir(x); andar(500); fechar(x);"
                               " r.n = pedidas.length; r.d = Object.keys(x.dados).length;")
                self.assertEqual(r, {"n": 0, "d": 0})

    def test_outra_area_de_trabalho(self):
        r = self.rodar("j.onCurrentDesktop = false; minimizar(j, true); minimizar(j, false);"
                       "j.visible = false; maximizar(j); r.n = pedidas.length;")
        self.assertEqual(r["n"], 0)

    def test_efeito_de_tela_cheia(self):
        """Overview open: it's the one animating the windows."""
        for nome, acao in ACOES.items():
            with self.subTest(nome):
                r = self.rodar(f"effects.hasActiveFullScreenEffect = true; {acao};"
                               "r.n = pedidas.length;")
                self.assertEqual(r["n"], 0)

    def test_avisos_na_tela_nao_se_deslocam(self):
        """Volume, brightness and the snap outline just fade in and out."""
        for tipo in ("onScreenDisplay", "outline", "splash"):
            with self.subTest(tipo):
                r = self.rodar(f"const x = abrir(janela({{{tipo}: true}})); andar(500); fechar(x);"
                               "r.t = pedidas.map(p => p.tipo);")
                self.assertEqual(r["t"], ["opacidade", "opacidade"])

    def test_janelas_do_plasma(self):
        """With a frame it's a settings window; without one it's up to Plasma."""
        r = self.rodar('const c = "plasmashell org.kde.plasmashell";'
                       "abrir(normal({nome: 'com', windowClass: c}));"
                       "abrir(normal({nome: 'sem', windowClass: c, hasDecoration: false}));"
                       "r.j = [...new Set(pedidas.map(p => p.janela))];")
        self.assertEqual(r["j"], ["com"])

    def test_respeita_outro_efeito(self):
        """The calendar belongs to slidingpopups, which may get there before or after us."""
        for tipo in ("menu", "normal"):
            for papel, evento in (("abrir", "abrir"), ("fechar", "fechar")):
                with self.subTest(tipo=tipo, papel=papel):
                    r = self.rodar(f"const a = {tipo}(); a.dados.{papel} = 'outro'; {evento}(a);"
                                   f"r.antes = pedidas.length; const b = {evento}({tipo}());"
                                   f"r.nosso = vivas.length; b.setData('{papel}', 'outro');"
                                   "r.depois = vivas.length; r.v = ver(b); r.s = sobras(b);")
                    self.assertEqual((r["antes"], r["depois"], r["s"]), (0, 0, 0))
                    self.assertGreater(r["nosso"], 0)
                    self.assertNeutro(r["v"])

    def test_fechar_no_meio_da_abertura(self):
        """Fades from wherever it is, without going opaque again or changing size."""
        for tipo, duracao in (("menu", 120), ("normal", 160)):
            with self.subTest(tipo):
                r = self.rodar(f"const x = abrir({tipo}()); andar(60); r.antes = ver(x);"
                               "fechar(x); r.depois = ver(x); andar(60); r.meio = ver(x);"
                               f"andar({duracao} - 61); r.fim = ver(x);"
                               "andar(999); r.n = vivas.length; r.s = sobras(x);")
                self.assertEqual(r["antes"], r["depois"])
                self.assertLess(r["meio"]["opacidade"], r["antes"]["opacidade"])
                self.assertLess(r["fim"]["opacidade"], 0.02)
                self.assertEqual((r["n"], r["s"]), (0, 0))

    def test_reabrir_no_meio_do_fechamento(self):
        """Restoring during a minimize goes back from where it is, and the other way around."""
        for estado in ("true", "false"):
            with self.subTest(minimizar_primeiro=estado):
                r = self.rodar(f"j.minimized = !{estado}; minimizar(j, {estado}); andar(100);"
                               "r.antes = ver(j); r.n = pedidas.length;"
                               f"minimizar(j, !{estado}); r.depois = ver(j);"
                               "r.novas = pedidas.length - r.n; andar(279); r.fim = ver(j);"
                               "andar(1); r.vivas = vivas.length; r.s = sobras(j);")
                self.assertEqual(r["antes"], r["depois"])
                self.assertEqual((r["novas"], r["vivas"], r["s"]), (0, 0, 0))
                alvo = 1 if estado == "true" else 0
                self.assertAlmostEqual(r["fim"]["opacidade"], alvo, delta=0.01)

    def test_vaivem_nao_prende_o_tamanho(self):
        """Restore, minimize and restore in a hurry; then the window fills the screen."""
        for icone in ("{x: 500, y: 1040, width: 40, height: 40}",
                      "{x: 0, y: 0, width: 0, height: 0}"):
            with self.subTest(icone):
                r = self.rodar(f"j.iconGeometry = {icone}; j.minimized = true;"
                               "minimizar(j, false); andar(100); minimizar(j, true); andar(40);"
                               "minimizar(j, false); andar(1000); r.parada = vivas.length; r.s = sobras(j);"
                               "maximizar(j); andar(1000); r.n = vivas.length; r.v = ver(j);")
                self.assertEqual((r["parada"], r["s"], r["n"]), (0, 0, 0))
                self.assertNeutro(r["v"])
                self.assertNotIn("tamanho", r["v"])

    def test_vaivem_com_animacao_perdida(self):
        """If one of the three is already gone, the others leave and a new set starts."""
        r = self.rodar("minimizar(j, true); andar(100); cancel(vivas[1].id);"
                       "minimizar(j, false); r.n = vivas.length;"
                       "r.t = vivas.map(a => a.para); andar(280); r.fim = vivas.length;")
        self.assertEqual((r["n"], r["fim"]), (3, 0))
        self.assertEqual(r["t"], [[800, 600], [0, 0], 1])

    def test_minimizar_de_novo_depois_de_terminar(self):
        r = self.rodar("for (const m of [true, false, true, false]) {"
                       " minimizar(j, m); andar(500); }"
                       "r.n = pedidas.length; r.v = ver(j);")
        self.assertEqual(r["n"], 12)
        self.assertNeutro(r["v"])

    def test_sem_icone_na_barra(self):
        """Shrinks towards its own center."""
        r = self.rodar("j.iconGeometry = {x: 0, y: 0, width: 0, height: 0}; minimizar(j, true);"
                       "r.p = Object.fromEntries(pedidas.map(p => [p.tipo, p.para]));")
        self.assertEqual(r["p"], {"tamanho": [0, 0], "translacao": [0, 0], "opacidade": 0})

    def test_sem_animacao_de_saida(self):
        for tipo in ("menu", "normal"):
            with self.subTest(tipo):
                r = self.rodar(f"fechar({tipo}({{skipsCloseAnimation: true}}));"
                               f"const x = abrir({tipo}({{skipsCloseAnimation: true}})); andar(50);"
                               "fechar(x); r.n = vivas.length; r.s = sobras(x);")
                self.assertEqual(r, {"n": 0, "s": 0})

    def test_redimensionar_no_meio_do_maximizar(self):
        r = self.rodar("maximizar(j); andar(50); r.n = vivas.length;"
                       "mudarTamanho(j, {x: 0, y: 0, width: 960, height: 1080});"
                       "r.v = ver(j); r.depois = vivas.length; r.s = sobras(j);")
        self.assertEqual((r["n"], r["depois"], r["s"]), (3, 0, 0))
        self.assertNeutro(r["v"])

    def test_maximizar_e_voltar_depressa(self):
        r = self.rodar("maximizar(j); andar(50); maximizar(j); r.n = vivas.length;"
                       "andar(999); r.v = ver(j); r.fim = vivas.length;")
        self.assertEqual((r["n"], r["fim"]), (3, 0))
        self.assertNeutro(r["v"])

    def test_duracoes_so_na_tabela(self):
        """No duration escapes Plasma's animation factor."""
        self.assertEqual(self.CODIGO.count("animationTime("), 1)
        self.assertNotRegex(self.CODIGO, r"duration:\s*\d")
        self.assertEqual(len(re.findall(r"\bms: \d+", self.CODIGO)), 6)


if __name__ == "__main__":
    unittest.main()
