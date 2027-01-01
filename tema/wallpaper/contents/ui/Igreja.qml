import QtQuick
import "cores.js" as Cores
import "data_sem_ano.js" as Data
import "horas_canonicas.js" as Horas

// The lock screen: the church, with the time inside the altar's arch. The password shows up
// in the middle, and then Plasma blurs all of this. main.qml opens it.
Item {
    id: root

    required property var configuration

    readonly property bool carregando: !resolvida && !limite
    readonly property bool resolvida: imagem.status === Image.Ready || imagem.status === Image.Error
    property bool limite: false
    property date agora: new Date()

    // How much the night darkens the church at each hour.
    readonly property var veus: ({ matinas: 0.08, laudes: 0.02, sexta: 0, vesperas: 0, completas: 0.04 })
    property real veu: 0

    function conferir() {
        const hora = new Date();
        const fixa = root.configuration.HoraFixa ?? -1;
        if (fixa >= 0) {
            hora.setHours(0, fixa, 0, 0);
        }
        const e = Horas.estado(hora.getHours() * 60 + hora.getMinutes());
        root.veu = root.veus[e.de] + (root.veus[e.para] - root.veus[e.de]) * e.mistura;
        root.agora = hora;
        passo.stop();
        if (fixa < 0) {
            passo.interval = Math.max(1, (60 - hora.getSeconds()) * 1000 - hora.getMilliseconds());
            passo.start();
        }
    }

    Component.onCompleted: conferir()
    onConfigurationChanged: conferir()

    Timer {
        interval: 5000
        running: true
        onTriggered: root.limite = true
    }

    // One step every full minute. After a suspend, it's the watcher that notices the jump.
    Timer {
        id: passo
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

    Rectangle {
        anchors.fill: parent
        color: Cores.void_
    }

    // The image covers the screen from the center, which is the church's axis. Everything is
    // measured in 1920x1080 pixels.
    Item {
        id: quadro
        readonly property real escala: Math.max(root.width / 1920, root.height / 1080)
        anchors.centerIn: parent
        width: 1920 * escala
        height: 1080 * escala

        Image {
            id: imagem
            anchors.fill: parent
            // At the size of the screen: a 4K photo on a smaller one is just memory thrown away.
            // The name only comes in once the size is known, or it would be opened twice.
            sourceSize: Qt.size(Math.ceil(width * Screen.devicePixelRatio), Math.ceil(height * Screen.devicePixelRatio))
            source: width > 0 ? Qt.resolvedUrl("../images/igreja.webp") : ""
            retainWhileLoading: true
            asynchronous: true
        }

        Rectangle {
            anchors.fill: parent
            color: Cores.void_
            opacity: root.veu
        }

        component Linha: Text {
            property real base
            property real tamanho
            y: (base * quadro.escala) - baselineOffset
            color: Cores.silver
            textFormat: Text.PlainText
            font.family: "Inter Display"
            font.pixelSize: Math.max(1, Math.round(tamanho * quadro.escala))
            renderType: Text.NativeRendering
        }

        // "3:05 PM": the numbers in the middle of the arch and a tiny PM next to them.
        Item {
            id: hora
            readonly property string inteira: root.agora.toLocaleTimeString(Qt.locale(), Locale.ShortFormat)
            readonly property string turno: [Qt.locale().amText, Qt.locale().pmText].find(
                t => t !== "" && inteira.includes(t)) ?? ""
            anchors.fill: parent

            Linha {
                id: numeros
                base: 645
                tamanho: 84
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.horizontalCenterOffset: turno.text === "" ? 0 : -(turno.width + 7 * quadro.escala) / 2
                font.weight: Font.Light
                font.features: ({ "tnum": 1 })
                text: hora.inteira.replace(hora.turno, "").trim()
            }

            Linha {
                id: turno
                base: 645
                tamanho: 19
                anchors.left: numeros.right
                anchors.leftMargin: 7 * quadro.escala
                opacity: 0.8
                text: hora.turno
            }
        }

        Linha {
            base: 676
            tamanho: 17
            anchors.horizontalCenter: parent.horizontalCenter
            opacity: 0.85
            text: root.agora.toLocaleDateString(
                Qt.locale(), Data.semAno(Qt.locale().dateFormat(Locale.LongFormat)))
        }
    }
}
