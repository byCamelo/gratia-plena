import org.kde.plasma.configuration

ConfigModel {
    ConfigCategory {
        name: Qt.locale().name.startsWith("pt") ? "Rosário" : "Rosary"
        icon: "view-calendar"
        source: "Opcoes.qml"
    }
}
