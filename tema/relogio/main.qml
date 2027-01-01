// The panel clock, with the theme's calendar.
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root

    property date agora: new Date()

    // Wakes up every full minute. The watcher notices when time jumps, like after a suspend.
    function conferir() {
        agora = new Date();
        minuto.interval = 60000 - agora.getSeconds() * 1000 - agora.getMilliseconds() + 20;
        minuto.restart();
    }
    Component.onCompleted: conferir()

    Timer {
        id: minuto
        onTriggered: root.conferir()
    }
    Loader {
        id: vigia
        source: "RelogioDoSistema.qml"
    }
    Connections {
        target: vigia.item
        function onTimeChanged() {
            root.conferir();
        }
    }

    // The notifications, dressed by this theme (see Mensageiro.qml). Plasma's widget for them may
    // load after the clock, so it tries a few times, and then leaves everything as it was.
    Loader {
        id: mensageiro
        active: false
        source: "Mensageiro.qml"
    }
    Timer {
        property int tentativas: 0
        interval: 1500
        running: mensageiro.status !== Loader.Ready && tentativas < 8
        repeat: true
        onTriggered: {
            tentativas++;
            mensageiro.active = false;
            mensageiro.active = true;
        }
    }

    // The light behind the apps (see Luzes.qml). Same story: the list of apps may come later.
    Loader {
        id: luzes
        active: false
        source: "Luzes.qml"
    }
    Timer {
        property int tentativas: 0
        interval: 1000
        running: !(luzes.item?.pronto ?? false) && tentativas < 10
        repeat: true
        onTriggered: {
            tentativas++;
            luzes.active = false;
            luzes.active = true;
        }
    }

    toolTipMainText: ""
    toolTipSubText: ""

    compactRepresentation: RelogioDaBarra {
        agora: root.agora
        Layout.minimumWidth: implicitWidth
        Layout.maximumWidth: implicitWidth
        // The calendar may lose focus and close before the click lands, so what counts is how it
        // was.
        property bool estavaAberto: false
        onPressed: estavaAberto = root.expanded
        onClicked: root.expanded = !estavaAberto
    }

    fullRepresentation: Calendario {
        agora: root.agora
        lingua: Plasmoid.configuration.LinguaDoRosario ?? ""
        aberto: root.expanded
        Layout.minimumWidth: implicitWidth
        Layout.minimumHeight: implicitHeight
        Layout.maximumWidth: implicitWidth
        Layout.maximumHeight: implicitHeight
    }
}
