// The clock's settings. Plasma ties cfg_LinguaDoRosario to the key with that name in
// config/main.xml.
import QtQuick
import QtQuick.Controls
import org.kde.kcmutils as KCM
import org.kde.kirigami as Kirigami

KCM.SimpleKCM {
    id: root

    property string cfg_LinguaDoRosario
    readonly property bool pt: Qt.locale().name.startsWith("pt")

    Kirigami.FormLayout {
        ComboBox {
            Kirigami.FormData.label: root.pt ? "Língua dos mistérios e das festas de Maria:"
                                             : "Language of the mysteries and Marian feasts:"
            textRole: "nome"
            valueRole: "lingua"
            model: [
                { lingua: "", nome: root.pt ? "A mesma do sistema" : "Same as the system" },
                { lingua: "pt", nome: "Português" }, { lingua: "en", nome: "English" },
                { lingua: "es", nome: "Español" }, { lingua: "fr", nome: "Français" },
                { lingua: "de", nome: "Deutsch" }, { lingua: "la", nome: "Latina" }
            ]
            currentIndex: Math.max(0, model.findIndex(l => l.lingua === root.cfg_LinguaDoRosario))
            onActivated: root.cfg_LinguaDoRosario = currentValue
        }
    }
}
