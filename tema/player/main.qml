// Mini player: what's playing, with controls, on a panel that drops from the top of the
// screen. Talks to anything that speaks MPRIS (Spotify, browsers, VLC...).
import QtQuick
import QtQuick.Layouts
import org.kde.ksvg as KSvg
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.private.mpris as Mpris

PlasmoidItem {
    id: root

    readonly property var tocador: mpris.currentPlayer
    readonly property bool tocando: tocador?.playbackStatus === Mpris.PlaybackStatus.Playing

    // Something to show: playing or paused. With nothing, the player isn't there at all.
    readonly property bool temMusica: (tocador?.track ?? "") !== ""

    Plasmoid.status: temMusica ? PlasmaCore.Types.PassiveStatus : PlasmaCore.Types.HiddenStatus
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation

    Mpris.Mpris2Model {
        id: mpris
    }
    // The apps with music. The first row is the automatic choice, which shows one of them.
    Instantiator {
        id: linhas
        model: mpris
        delegate: QtObject {
            required property var model
        }
    }
    // Goes to the next app. If it's the one automatic would show anyway, goes back to automatic.
    // That way every click changes something, and a full round passes through it.
    function trocarFonte() {
        const programa = n => linhas.objectAt(n)?.model.container;
        let atual = linhas.count - 1;
        while (atual > 0 && programa(atual) !== tocador) {
            atual--;
        }
        const proximo = atual % (linhas.count - 1) + 1;
        mpris.currentIndex = programa(proximo) === programa(0) ? 0 : proximo;
    }

    // An auto-hiding panel opens when the mouse hits the edge of the screen, even if it's empty.
    // So its window goes away too, but only if the player is alone on it: nobody wants to lose
    // their main panel because the music stopped. In edit mode it stays, or you couldn't
    // configure it.
    readonly property bool sozinho: Plasmoid.containment?.applets.length === 1
    readonly property bool editando: Plasmoid.containment?.corona?.editMode ?? false
    readonly property var painel: root.Window.window
    readonly property bool aberto: temMusica || editando || !sozinho
    function abrirOuNao() {
        if (painel && painel.visible !== aberto) {
            painel.visible = aberto;
        }
    }
    onAbertoChanged: abrirOuNao()
    onPainelChanged: Qt.callLater(abrirOuNao)

    // The player draws its own frame, so the panel under it goes away. Same rule: only if the
    // player is alone there. Plasma measures the clickable area by that background, and without
    // it the clicks would go right through. So "medida", which nobody sees, gives the measure
    // first, and only then the background leaves. In the other order Plasma doesn't notice.
    property bool semFundo: false
    property Item desenhoDoPainel: null
    function medirDeNovo() {
        semFundo = false;
        espera.restart();
    }
    onSozinhoChanged: medirDeNovo()
    onHeightChanged: medirDeNovo()
    Timer {
        id: espera
        interval: 400
        running: true
        onTriggered: {
            let item = root.parent;
            while (item && item.panelMask === undefined) {
                item = item.parent;
            }
            root.desenhoDoPainel = item;
            root.semFundo = root.sozinho && item !== null;
        }
    }
    KSvg.FrameSvgItem {
        id: medida
        anchors.fill: parent
        opacity: 0
        imagePath: "solid/widgets/panel-background"
    }
    Binding {
        target: root.desenhoDoPainel
        property: "panelMask"
        value: medida.mask
        when: root.sozinho && root.desenhoDoPainel !== null
    }
    Binding {
        target: root.semFundo ? Plasmoid.containment : null
        property: "backgroundHints"
        value: PlasmaCore.Types.NoBackground
        when: root.semFundo
    }

    fullRepresentation: Player {
        tocador: root.tocador
        tocando: root.tocando
        fontes: Math.max(1, linhas.count - 1)
        repeticao: [Mpris.LoopStatus.Playlist, Mpris.LoopStatus.Track]
            .indexOf(root.tocador?.loopStatus) + 1
        onRepetir: root.tocador.loopStatus = [Mpris.LoopStatus.Playlist, Mpris.LoopStatus.Track,
                                              Mpris.LoopStatus.None][repeticao]
        onTrocarFonte: root.trocarFonte()
        Layout.minimumWidth: implicitWidth
        Layout.preferredWidth: implicitWidth
        Layout.maximumWidth: implicitWidth
    }
}
