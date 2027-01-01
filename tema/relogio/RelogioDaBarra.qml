// Time and date on the panel: thin and a bit dim, they light up under the mouse.
import QtQuick
import "cores.js" as Cores

MouseArea {
    id: root

    property date agora

    implicitWidth: Math.max(hora.implicitWidth, data.implicitWidth) + 16
    hoverEnabled: true
    Accessible.role: Accessible.Button
    Accessible.name: hora.text + ", " + data.text

    Column {
        anchors.centerIn: parent
        spacing: 1
        opacity: root.containsMouse ? 1 : 0.9
        Behavior on opacity { NumberAnimation { duration: 180; easing.type: Easing.OutQuint } }

        Text {
            id: hora
            anchors.horizontalCenter: parent.horizontalCenter
            text: root.agora.toLocaleTimeString(Qt.locale(), Locale.ShortFormat)
            color: Cores.silver
            font.family: "Inter Display"
            font.weight: Font.Light
            font.pixelSize: 13
        }
        Text {
            id: data
            anchors.horizontalCenter: parent.horizontalCenter
            text: root.agora.toLocaleDateString(Qt.locale(), "ddd, d MMM")
            color: Cores.silver
            font.family: "Inter Display"
            font.weight: Font.Light
            font.pixelSize: 11
        }
    }
}
