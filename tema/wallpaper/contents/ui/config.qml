import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

// What shows up in "Configure Desktop and Wallpaper". Plasma ties each cfg_Something to the key
// with that name in config/main.xml.
Kirigami.FormLayout {
    id: root

    twinFormLayouts: typeof parentLayout === "undefined" ? [] : parentLayout
    property alias cfg_Evangelho: caixa.checked
    property string cfg_LinguaDoEvangelho
    property alias formLayout: root
    readonly property bool pt: Qt.locale().name.startsWith("pt")

    CheckBox {
        id: caixa
        Kirigami.FormData.label: root.pt ? "Na área de trabalho:" : "On the desktop:"
        text: root.pt ? "Evangelho do dia no canto" : "Gospel of the day in the corner"
    }

    ComboBox {
        Kirigami.FormData.label: root.pt ? "Língua do evangelho:" : "Gospel language:"
        enabled: caixa.checked
        textRole: "nome"
        valueRole: "lingua"
        model: [
            { lingua: "", nome: root.pt ? "A mesma do sistema" : "Same as the system" },
            { lingua: "pt", nome: "Português" }, { lingua: "en", nome: "English" },
            { lingua: "es", nome: "Español" }, { lingua: "fr", nome: "Français" },
            { lingua: "de", nome: "Deutsch" }, { lingua: "la", nome: "Latina" },
            { lingua: "ru", nome: "Русский" }
        ]
        currentIndex: Math.max(0, model.findIndex(l => l.lingua === root.cfg_LinguaDoEvangelho))
        onActivated: root.cfg_LinguaDoEvangelho = currentValue
    }
}
