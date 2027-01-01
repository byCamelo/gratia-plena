import QtQuick
import org.kde.kirigami as Kirigami
import "cores.js" as Cores
import "horas_canonicas.js" as Horas

// Our Lady of Sorrows, only on the desktop. The photo is always underneath: if the light
// effect doesn't load, she's still there, just not moving. main.qml opens this.
Item {
    id: root

    required property var configuration

    readonly property bool carregando: !resolvida && !limite
    readonly property bool resolvida: imagem.status === Image.Ready || imagem.status === Image.Error
    property bool limite: false

    // If you turned off the system's animations, you want it still. Fair enough.
    readonly property bool viva: Kirigami.Units.longDuration > 1

    // How much each hour changes the whole photo: red, green and blue.
    readonly property var tons: ({
        matinas: [0.80, 0.86, 0.97],
        laudes: [0.95, 0.99, 1.05],
        sexta: [1, 1, 1],
        vesperas: [1.03, 0.98, 0.94],
        completas: [0.88, 0.92, 1]
    })
    property vector4d tom: Qt.vector4d(1, 1, 1, 1)

    function conferir() {
        const fixa = root.configuration.HoraFixa ?? -1;
        const agora = new Date();
        const e = Horas.estado(fixa >= 0 ? fixa : agora.getHours() * 60 + agora.getMinutes()
                                                  + agora.getSeconds() / 60);
        const t = root.tons[e.de].map((de, i) => de + (root.tons[e.para][i] - de) * e.mistura);
        root.tom = Qt.vector4d(t[0], t[1], t[2], 1);
    }

    Component.onCompleted: conferir()

    Timer {
        interval: 5000
        running: true
        onTriggered: root.limite = true
    }

    // Going from one hour to the next, each step is smaller than one color level.
    Timer {
        interval: 10000
        running: true
        repeat: true
        onTriggered: root.conferir()
    }

    Rectangle {
        anchors.fill: parent
        color: Cores.void_
    }

    // The photo covers the screen from the center, where the Fedora logo is.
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
            source: width > 0 ? Qt.resolvedUrl("../images/dolorosa.webp") : ""
            retainWhileLoading: true
            asynchronous: true
        }

        Image {
            id: relevo
            source: Qt.resolvedUrl("../images/dolorosa-mapa.webp")
            asynchronous: true
            visible: false
        }

        ShaderEffect {
            id: luz
            anchors.fill: parent
            visible: imagem.status === Image.Ready && relevo.status === Image.Ready
                     && status !== ShaderEffect.Error
            property var foto: imagem
            property var mapa: relevo
            property real volta: 0
            property real movimento: root.viva ? 1 : 0
            property vector4d tom: root.tom
            fragmentShader: Qt.resolvedUrl("../images/dolorosa-luz.frag.qsb")
            blending: false
        }
    }

    // The Gospel of the day, down in the left corner, where the photo is just dark wall.
    Loader {
        id: evangelho
        active: root.configuration.Evangelho ?? true
        source: "Evangelho.qml"
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: 62 * quadro.escala
        Binding { target: evangelho.item; property: "escala"; value: quadro.escala }
        Binding { target: evangelho.item; property: "diaFixo"; value: root.configuration.DiaFixo ?? "" }
        Binding { target: evangelho.item; property: "linguaEscolhida"; value: root.configuration.LinguaDoEvangelho ?? "" }
    }

    Loader {
        id: vigia
        active: root.viva
        source: "Coberta.qml"
        anchors.fill: parent
    }

    // Everything moves so slowly that 12 frames per second is plenty, and the GPU barely works.
    Timer {
        interval: 83
        repeat: true
        running: root.viva && luz.visible && root.visible && !(vigia.item?.coberta ?? false)
        onTriggered: luz.volta = (Date.now() % 900000) / 900000
    }
}
