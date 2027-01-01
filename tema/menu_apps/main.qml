// The theme's app menu. Under the hood it's the same models as Plasma's menu.
import QtQuick
import QtQuick.Layouts
import org.kde.coreaddons as KCoreAddons
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid
import org.kde.plasma.private.kicker as Kicker

PlasmoidItem {
    id: root

    hideOnWindowDeactivate: true
    toolTipMainText: ""
    toolTipSubText: ""

    Kicker.RootModel {
        id: modeloApps
        autoPopulate: true
        appletInterface: root
        flat: true
        sorted: true
        showSeparators: false
        showRootSeparator: false
        showTopLevelItems: false
        showAllApps: true
        showAllAppsCategorized: false
        showRecentApps: false
        showRecentDocs: false
        showPowerSession: false
        showFavoritesPlaceholder: false

        Component.onCompleted: {
            // People coming from Plasma's menu keep their favorites.
            const antigo = Plasmoid.configuration.cliente;
            favoritesModel.initForClient(
                antigo || "gratiaplena.menu.favoritos.instance-" + Plasmoid.id);
            if (!antigo && !Plasmoid.configuration.favoritosPostos) {
                favoritesModel.portOldFavorites(Plasmoid.configuration.favoritos);
                Plasmoid.configuration.favoritosPostos = true;
            }
        }
    }
    Kicker.RunnerModel {
        id: modeloBusca
        appletInterface: root
        favoritesModel: modeloApps.favoritesModel
        mergeResults: true
    }
    Kicker.SystemModel {
        id: modeloSessao
    }
    KCoreAddons.KUser {
        id: usuario
    }

    compactRepresentation: MouseArea {
        Accessible.role: Accessible.Button
        Accessible.name: "Menu de aplicativos"
        hoverEnabled: true
        // The menu may lose focus and close before the click lands, so what counts is how it was.
        property bool estavaAberto: false
        onPressed: estavaAberto = root.expanded
        onClicked: root.expanded = !estavaAberto

        Kirigami.Icon {
            id: icone
            anchors.fill: parent
            source: "gratia-plena-menu"
            active: parent.containsMouse
        }
        Estrelas {
            id: estrelas
            anchors.centerIn: icone
            width: icone.paintedWidth
            height: icone.paintedHeight
        }
        Loader {
            id: vigia
            source: "RelogioDoSistema.qml"
        }
        Connections {
            target: vigia.item
            function onTimeChanged() {
                estrelas.agora = new Date();
            }
        }
    }

    fullRepresentation: Menu {
        aplicativos: modeloApps
        busca: modeloBusca
        sessao: modeloSessao
        nome: usuario.fullName || usuario.loginName
        rosto: usuario.faceIconUrl
        aberto: root.expanded
        focus: true
        Layout.minimumWidth: implicitWidth
        Layout.minimumHeight: implicitHeight
        Layout.maximumWidth: implicitWidth
        Layout.maximumHeight: implicitHeight
        onFechar: root.expanded = false
        // The menu's own background (solid/dialogs/background.svg over in the style).
        Window.onWindowChanged: {
            if (Window.window && "backgroundHints" in Window.window) {
                Window.window.backgroundHints = 1; // PlasmaWindow.SolidBackground
            }
        }
    }
}
