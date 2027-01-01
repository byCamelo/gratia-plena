// The messenger: gives Plasma's notifications this theme's face. Plasma still does all the work
// (where they go, how long they stay, do not disturb, the actions, the history). Each window it
// opens gets a Recado over what was drawn there, and that's all.
// This goes into Plasma's own notification widget, which isn't a promise of theirs. So the clock
// opens it through a Loader: if a new version changes something, the usual notifications come
// back and nothing else notices.
import QtQuick
import org.kde.notificationmanager as Notificacoes
import plasma.applet.org.kde.plasma.notifications as Plasma

Item {
    id: root

    readonly property var janelas: Plasma.Globals.popupInstantiator

    function vestir(janela) {
        // Files being copied have their own progress, buttons and details: those stay as they are.
        if (!janela?.modelInterface || !janela.mainItem || janela.type === Notificacoes.Notifications.JobType) {
            return;
        }
        const novo = recado.createObject(janela.mainItem, { janela: janela });
        // The size changed, so Plasma has to line them up again.
        novo.mudou.connect(() => Qt.callLater(Plasma.Globals.positionPopups));
        Qt.callLater(Plasma.Globals.positionPopups);
    }

    Component {
        id: recado
        Recado {}
    }
    Connections {
        target: root.janelas
        function onObjectAdded(linha, janela) {
            root.vestir(janela);
        }
    }
    Component.onCompleted: {
        for (let i = 0; i < janelas.count; i++) {
            vestir(janelas.objectAt(i));
        }
    }
}
