import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

// What shows up in "Configure Desktop and Wallpaper". Plasma ties cfg_Evangelho to the key with
// that name in config/main.xml.
Kirigami.FormLayout {
    id: root

    twinFormLayouts: typeof parentLayout === "undefined" ? [] : parentLayout
    property alias cfg_Evangelho: caixa.checked
    property alias formLayout: root

    CheckBox {
        id: caixa
        readonly property bool pt: Qt.locale().name.startsWith("pt")
        Kirigami.FormData.label: pt ? "Na área de trabalho:" : "On the desktop:"
        text: pt ? "Evangelho do dia no canto" : "Gospel of the day in the corner"
    }
}
