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
        aberto: root.expanded
        Layout.minimumWidth: implicitWidth
        Layout.minimumHeight: implicitHeight
        Layout.maximumWidth: implicitWidth
        Layout.maximumHeight: implicitHeight
    }
}
