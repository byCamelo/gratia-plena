/*
    GRATIA PLENA: movimento de menus, avisos e janelas.

    Substitui fadingpopups, scale, squash e maximize, do KWin. Os filtros de
    janelas e o cálculo da geometria foram adaptados deles.

    SPDX-FileCopyrightText: 2012 Martin Gräßlin <mgraesslin@kde.org>
    SPDX-FileCopyrightText: 2018, 2021 Vlad Zahorodnii <vlad.zahorodnii@kde.org>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

"use strict";

// Duration before Plasma's animation factor. Out curves arrive fast and land slowly, and
// that's what makes it feel light.
const MOVIMENTOS = {
    popupAbre: {ms: 180, curva: QEasingCurve.OutQuint},
    popupFecha: {ms: 120, curva: QEasingCurve.OutCubic},
    janelaAbre: {ms: 240, curva: QEasingCurve.OutQuint},
    janelaFecha: {ms: 160, curva: QEasingCurve.InOutCubic},
    minimiza: {ms: 280, curva: QEasingCurve.InOutCubic}, // and restore
    maximiza: {ms: 260, curva: QEasingCurve.OutQuint},
};
const SUBIDA = 10; // px
const ESCALA_AO_ABRIR = 0.96;
const ESCALA_AO_FECHAR = 0.98;

// Windows that already have their own animation or shouldn't have any. With tags, it only
// applies to windows that have the tag.
const INTOCADAS = {
    "ksmserver ksmserver": [],
    "ksmserver-logout-greeter ksmserver-logout-greeter": [],
    "kscreenlocker_greet kscreenlocker_greet": [],
    "ksplashqml ksplashqml": [],
    "spectacle org.kde.spectacle": ["region-editor"],
};

/** "popup", "aviso" (só aparece e some), "janela" ou null (não animar). */
function tipoDe(window) {
    const etiquetas = INTOCADAS[window.windowClass];
    if (etiquetas && (etiquetas.length === 0 || etiquetas.includes(window.tag))) {
        return null;
    }
    if (window.lockScreen || window.desktopWindow || window.dock) {
        return null;
    }
    if (window.onScreenDisplay || window.outline || window.splash || window.dndIcon) {
        return "aviso";
    }
    if (window.popupWindow || window.toolbar || window.appletPopup) {
        return "popup";
    }
    if (!window.managed) {
        // Utility windows are little lists, like the one in Firefox's address bar.
        return window.utility ? null : "popup";
    }
    // Every Plasma window has the same class; the settings ones are those with a frame.
    if (window.windowClass === "plasmashell plasmashell"
            || window.windowClass === "plasmashell org.kde.plasmashell") {
        return window.hasDecoration ? "janela" : null;
    }
    return window.hasDecoration || window.normalWindow || window.dialog ? "janela" : null;
}

// --- Helpers. Running animations are kept on the window itself: gpAbrir, gpFechar, gpIcone,
// gpForma and gpFusao.

const par = (value1, value2) => ({value1, value2});

function duracao(movimento) {
    return animationTime(movimento.ms);
}

function forcarDesfoque(window, valor) {
    window.setData(Effect.WindowForceBackgroundContrastRole, valor);
    window.setData(Effect.WindowForceBlurRole, valor);
}

/** Devolve os ids. Com as animações desligadas, a duração é de 1 ms. */
function animar(window, movimento, animations, keepAlive) {
    forcarDesfoque(window, true);
    return animate({window, duration: duracao(movimento), curve: movimento.curva, keepAlive,
        animations});
}

/** Interrompe a animação guardada em nome; a janela volta a ficar inteira. */
function interromper(window, nome) {
    const ids = window[nome];
    delete window[nome];
    if (ids && cancel(ids)) {
        forcarDesfoque(window, null);
    }
}

// --- Open and close

function aoAbrir(window) {
    acompanhar(window);
    const tipo = tipoDe(window);
    if (!tipo || effects.hasActiveFullScreenEffect || !window.visible
            || !effect.grab(window, Effect.WindowAddedGrabRole)) {
        return;
    }
    const partes = [{type: Effect.Opacity, from: 0, to: 1}];
    if (tipo === "popup") {
        partes.push({type: Effect.Translation, from: par(0, SUBIDA), to: par(0, 0)});
    } else if (tipo === "janela") {
        partes.push({type: Effect.Scale, from: ESCALA_AO_ABRIR, to: 1});
    }
    const movimento = tipo === "janela" ? MOVIMENTOS.janelaAbre : MOVIMENTOS.popupAbre;
    window.gpAbrir = animar(window, movimento, partes, true);
}

function aoFechar(window) {
    const tipo = tipoDe(window);
    if (!tipo || effects.hasActiveFullScreenEffect || !window.visible
            || window.skipsCloseAnimation
            || !effect.grab(window, Effect.WindowClosedGrabRole)) {
        interromper(window, "gpAbrir"); // otherwise it would keep the window on screen
        return;
    }
    const movimento = tipo === "janela" ? MOVIMENTOS.janelaFecha : MOVIMENTOS.popupFecha;
    if (sumirDeOndeEsta(window, tipo, duracao(movimento))) {
        return;
    }
    const partes = [{type: Effect.Opacity, from: 1, to: 0}];
    if (tipo === "janela") {
        partes.push({type: Effect.Scale, from: 1, to: ESCALA_AO_FECHAR});
    }
    window.gpFechar = animar(window, movimento, partes, true);
}

/**
 * Fechada no meio da abertura: some de onde está, sem saltar para opaca.
 * A curva continua a de abrir, porque o retarget não a troca.
 */
function sumirDeOndeEsta(window, tipo, tempo) {
    const ids = window.gpAbrir;
    if (!ids || !retarget(ids[0], 0, tempo)) {
        return false;
    }
    // They all end on the same frame. One left over and the window would show up again.
    if (ids.length > 1) {
        retarget(ids[1], tipo === "janela" ? ESCALA_AO_FECHAR : par(0, 0), tempo);
    }
    window.gpFechar = ids;
    delete window.gpAbrir;
    return true;
}

/** Outro efeito, como o slidingpopups, tomou a janela depois de nós. */
function aoMudarDados(window, papel) {
    if (papel === Effect.WindowAddedGrabRole && effect.isGrabbed(window, papel)) {
        interromper(window, "gpAbrir");
    } else if (papel === Effect.WindowClosedGrabRole && effect.isGrabbed(window, papel)) {
        interromper(window, "gpFechar");
    }
}

// --- Minimize and restore

function aoMudarMinimizada(window) {
    if (effects.hasActiveFullScreenEffect || !window.onCurrentDesktop) {
        interromper(window, "gpIcone");
        return;
    }

    const janela = window.geometry;
    const centro = {x: janela.x + janela.width / 2, y: janela.y + janela.height / 2,
        width: 0, height: 0};
    const icone = window.iconGeometry;
    const alvo = icone.width !== 0 && icone.height !== 0 ? icone : centro;
    const naJanela = [par(janela.width, janela.height), par(0, 0), 1];
    const noIcone = [par(alvo.width, alvo.height), distancia(alvo, janela), 0];
    const [de, para] = window.minimized ? [naJanela, noIcone] : [noIcone, naJanela];

    // Change your mind halfway and each one gets a new target. redirect is no good here: KWin
    // never finishes the animation it sends back.
    if (window.gpIcone) {
        const tempo = duracao(MOVIMENTOS.minimiza);
        if (window.gpIcone.every((id, i) => retarget(id, para[i], tempo))) {
            return;
        }
        interromper(window, "gpIcone");
    }
    window.gpIcone = animar(window, MOVIMENTOS.minimiza,
        [Effect.Size, Effect.Translation, Effect.Opacity].map(
            (type, i) => ({type, from: de[i], to: para[i]})), false);
}

/** Quanto deslocar b para o centro dela cair no centro de a. */
function distancia(a, b) {
    return par(a.x - b.x - (b.width - a.width) / 2, a.y - b.y - (b.height - a.height) / 2);
}

// --- Maximize and back

// The old image has to be saved before the window changes size.
function antesDeMaximizar(window) {
    interromper(window, "gpForma");
    delete window.gpAntes;
    if (effects.hasActiveFullScreenEffect || !window.visible) {
        interromper(window, "gpFusao");
        return;
    }
    window.gpAntes = Object.assign({}, window.geometry);
    const tempo = duracao(MOVIMENTOS.maximiza);
    if (!window.gpFusao || !retarget(window.gpFusao, 1, tempo)) {
        window.gpFusao = animar(window, MOVIMENTOS.maximiza,
            [{type: Effect.CrossFadePrevious, from: 0, to: 1}], false);
    }
}

function depoisDeMaximizar(window) {
    if (!window.gpAntes || !window.visible) {
        return;
    }
    const antes = window.gpAntes;
    const agora = window.geometry;
    window.gpForma = animar(window, MOVIMENTOS.maximiza, [
        {type: Effect.Size, from: par(antes.width, antes.height),
            to: par(agora.width, agora.height)},
        {type: Effect.Translation, from: distancia(antes, agora), to: par(0, 0)},
    ], false);
    // They all end on the same frame.
    retarget(window.gpFusao, 1, duracao(MOVIMENTOS.maximiza));
}

function aoMudarGeometria(window, anterior) {
    const mesmoTamanho = (a, b) => a.width === b.width && a.height === b.height;
    if (window.gpForma && !mesmoTamanho(window.geometry, anterior)
            && !mesmoTamanho(window.gpAntes, anterior)) {
        interromper(window, "gpForma"); // resized halfway through
        interromper(window, "gpFusao");
        delete window.gpAntes;
    }
}

// --- Connections

function acompanhar(window) {
    window.minimizedChanged.connect(() => aoMudarMinimizada(window));
    window.windowFrameGeometryChanged.connect(aoMudarGeometria);
    window.windowMaximizedStateAboutToChange.connect(antesDeMaximizar);
    window.windowMaximizedStateChanged.connect(depoisDeMaximizar);
}

effect.animationEnded.connect(window => forcarDesfoque(window, null));
effects.windowAdded.connect(aoAbrir);
effects.windowClosed.connect(aoFechar);
effects.windowDataChanged.connect(aoMudarDados);
for (const window of effects.stackingOrder) {
    acompanhar(window);
}
