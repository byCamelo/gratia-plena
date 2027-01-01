// Mini player: what's playing, with controls, on a panel that drops from the top of the
// screen. Talks to anything that speaks MPRIS (Spotify, browsers, VLC...).
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.private.mpris as Mpris

PlasmoidItem {
    id: root

    readonly property var tocador: mpris.currentPlayer
    readonly property bool tocando: tocador?.playbackStatus === Mpris.PlaybackStatus.Playing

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

    fullRepresentation: Player {
        tocador: root.tocador
        tocando: root.tocando
        fontes: Math.max(1, linhas.count - 1)
        repeticao: [Mpris.LoopStatus.Playlist, Mpris.LoopStatus.Track]
            .indexOf(root.tocador?.loopStatus) + 1
        onRepetir: root.tocador.loopStatus = [Mpris.LoopStatus.Playlist, Mpris.LoopStatus.Track,
                                              Mpris.LoopStatus.None][repeticao]
        onTrocarFonte: root.trocarFonte()
        folgaX: 6
        folgaY: 3
        Layout.minimumWidth: implicitWidth
        Layout.preferredWidth: implicitWidth
        Layout.maximumWidth: implicitWidth
    }
}
