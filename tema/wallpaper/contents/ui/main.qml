import QtQuick
import org.kde.plasma.plasmoid

// CAREFUL: this file is also the lock screen's background, and Plasma 6.8 crashes if it
// doesn't load. The session gets stuck with no password field. So it only imports the bare
// minimum and opens the rest through a Loader: if something breaks there, you lose the image
// but the password still works.
WallpaperItem {
    id: root

    Loader {
        id: imagem
        anchors.fill: parent
    }

    // The lock screen, the only place with a clock, gets the church; the desktop gets the
    // Dolorosa.
    readonly property string arquivo: configuration?.Relogio ?? true ? "Igreja.qml" : "Dolorosa.qml"
    property string aberto: ""
    // This also changes before everything is ready, and that would open the image twice.
    onArquivoChanged: if (aberto !== "" && aberto !== arquivo) abrir()

    function abrir() {
        aberto = arquivo;
        imagem.setSource(arquivo, { configuration: Qt.binding(() => root.configuration) });
    }

    Component.onCompleted: {
        abrir();
        // Holds the splash screen while the image loads. It has to be here: WallpaperItem sets
        // "loading" to false once it's done being created.
        loading = Qt.binding(() => imagem.item?.carregando ?? false);
    }
}
