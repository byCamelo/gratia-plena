// Is there a window covering this whole screen? If so, there's nobody to see the haze move, and
// Dolorosa.qml lets the computer rest. In its own file because these modules are Plasma's: if one
// goes away, she just keeps moving all the time.
import QtQuick
import org.kde.kwindowsystem
import org.kde.taskmanager as Janelas

Item {
    id: root

    property int quantas: 0
    readonly property bool coberta: quantas > 0 && !KWindowSystem.showingDesktop

    function contar() {
        let n = 0;
        for (let i = 0; i < vigias.count; i++) {
            n += vigias.objectAt(i)?.cobre ? 1 : 0;
        }
        quantas = n;
    }

    Janelas.VirtualDesktopInfo { id: areas }
    Janelas.ActivityInfo { id: atividades }
    Janelas.TasksModel {
        id: janelas
        groupMode: Janelas.TasksModel.GroupDisabled
        filterByScreen: true
        screenGeometry: Qt.rect(root.Screen.virtualX, root.Screen.virtualY, root.Screen.width, root.Screen.height)
        filterByVirtualDesktop: true
        virtualDesktop: areas.currentDesktop
        filterByActivity: true
        activity: atividades.currentActivity
        filterMinimized: true
    }
    Instantiator {
        id: vigias
        model: janelas
        delegate: QtObject {
            required property var model
            readonly property bool cobre: (model.IsMaximized || model.IsFullScreen) && !model.IsMinimized
            onCobreChanged: root.contar()
        }
        onObjectAdded: root.contar()
        onObjectRemoved: Qt.callLater(root.contar)
    }
}
