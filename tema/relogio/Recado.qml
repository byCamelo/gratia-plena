// One notification. In Scripture, news comes by an angel: the clouds and angels from the dome of
// the church, in the same dark room as the player, with the light falling on them. The light
// moves while the message is on screen, and the thread below says how long it still has.
// Right click shows Plasma's own version, with everything it has.
import QtQuick
import QtQuick.Effects
import QtQuick.Shapes
import org.kde.kirigami as Kirigami
import "cores.js" as Cores

Item {
    id: root

    // The window that Plasma opened, and what it knows about the message.
    required property var janela
    signal mudou
    onAlturaChanged: mudou()
    onMostrarChanged: mudou()
    readonly property var aviso: janela.modelInterface
    readonly property bool urgente: janela.isCritical && aviso.urgency === 4
    // Lists from another object don't tell when they change, so I copy them.
    property var acoes: []
    function lerAcoes() {
        const nomes = Array.from(aviso.actionNames);
        acoes = nomes.map((nome, i) => ({ nome: nome, texto: aviso.actionLabels[i] ?? "" }));
    }
    Component.onCompleted: lerAcoes()
    Connections {
        target: root.aviso
        function onActionNamesChanged() { root.lerAcoes(); }
        function onActionLabelsChanged() { root.lerAcoes(); }
    }
    property bool original: false
    readonly property bool mostrar: !original
    // While you write, Plasma gives this window the keyboard and stops counting the time.
    property bool respondendo: false
    function responder(sim) {
        respondendo = sim;
        aviso.replying = sim;
        if (sim) {
            aviso.forceActiveFocusRequested();
            resposta.forceActiveFocus();
        }
    }
    // From 1 to 0 while it's on screen. The ones that stay don't count.
    readonly property real resta: aviso.timeout > 0 ? Math.min(1, aviso.remainingTime / aviso.timeout) : 1
    readonly property bool conta: aviso.timeout > 0
    // Each message shows another piece of the sky.
    readonly property real pedaco: (Number(janela.notificationId) * 0.382) % 1

    // a very deep blue, not black
    readonly property color treva: Qt.tint(Qt.darker(Cores.void_, 1.8), Qt.alpha(Cores.imperial, 0.2))
    readonly property color lume: Qt.lighter(Qt.tint(Cores.silver, Qt.alpha(Cores.ouro, urgente ? 0.9 : 0.25)), urgente ? 1 : 1.2)
    readonly property int curva: 10
    readonly property int largura: 380
    readonly property int altura: Math.max(88, palavras.implicitHeight + 29)

    x: -janela.leftPadding
    y: -janela.topPadding
    z: 1000
    width: janela.width
    height: janela.height
    visible: mostrar

    Binding { target: root.janela; property: "width"; value: root.largura; when: root.mostrar }
    Binding { target: root.janela; property: "height"; value: root.altura; when: root.mostrar }
    // What Plasma drew stays there, out of sight and out of reach.
    readonly property var deles: Array.from(janela.mainItem.children).filter(item => item !== root)
    Instantiator {
        model: root.deles
        delegate: Binding {
            required property var modelData
            target: modelData
            property: "opacity"
            value: 0
            when: root.mostrar
        }
    }

    Rectangle {
        id: cantos
        anchors.fill: parent
        radius: root.curva
        visible: false
        layer.enabled: true
        layer.smooth: true
    }
    Item {
        anchors.fill: parent
        layer.enabled: true
        layer.effect: MultiEffect {
            maskEnabled: true
            maskSource: cantos
            maskThresholdMin: 0.5
            maskSpreadAtMin: 1
            autoPaddingEnabled: false
        }

        Rectangle {
            anchors.fill: parent
            color: root.treva
        }
        Image {
            id: anjos
            source: "sem_capa.webp"
            x: root.width * 0.42
            width: root.width * 0.9
            height: width * 2 / 3
            y: -(height - root.height) * (0.15 + 0.65 * root.pedaco)
            mipmap: true
            visible: false
        }
        MultiEffect {
            anchors.fill: anjos
            source: anjos
            autoPaddingEnabled: false
            contrast: 0.12
            brightness: 0.02
            colorization: 0.68
            colorizationColor: Cores.royal
        }
        // The dark, with a hole where the light is. It opens when the message arrives.
        Shape {
            id: luz
            property real abre: 0
            NumberAnimation on abre { to: 1; duration: 1100; easing.type: Easing.OutCubic }
            x: root.width * (0.74 + 0.14 * root.resta) - width / 2
            y: root.height * 0.45 - height / 2
            width: 3000
            height: 1600
            transform: Scale {
                origin.x: 1500
                origin.y: 800
                xScale: 1.25 * (0.35 + 0.65 * luz.abre)
                yScale: 0.35 + 0.65 * luz.abre
            }
            ShapePath {
                strokeWidth: -1
                fillGradient: RadialGradient {
                    centerX: 1500
                    centerY: 800
                    focalX: 1500
                    focalY: 800
                    centerRadius: 112
                    GradientStop { position: 0; color: Qt.alpha(root.treva, 0.05) }
                    GradientStop { position: 0.3; color: Qt.alpha(root.treva, 0.22) }
                    GradientStop { position: 0.65; color: Qt.alpha(root.treva, 0.7) }
                    GradientStop { position: 1; color: Qt.alpha(root.treva, 0.96) }
                }
                PathSvg { path: "M0 0H3000V1600H0Z" }
            }
        }
        // The side with the words is always dark.
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.52; color: root.treva }
                GradientStop { position: 0.74; color: Qt.alpha(root.treva, 0.72) }
                GradientStop { position: 1; color: Qt.alpha(root.treva, 0) }
            }
        }
        Image {
            anchors.fill: parent
            source: "grao.webp"
            fillMode: Image.Tile
            opacity: 0.045
        }
    }
    Rectangle {
        anchors.fill: parent
        radius: root.curva
        color: "transparent"
        border.width: 1
        border.color: root.urgente ? Qt.alpha(Cores.ouro, 0.6) : Qt.alpha(Cores.silver, 0.14)
    }

    HoverHandler { id: mouse }
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
        cursorShape: root.aviso.hasDefaultAction ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: evento => {
            if (evento.button === Qt.RightButton) {
                root.original = true;
            } else if (evento.button === Qt.MiddleButton) {
                root.fechar();
            } else if (root.aviso.hasDefaultAction) {
                root.aviso.defaultActionInvoked();
            }
        }
    }
    function fechar() {
        if (aviso.closable) {
            aviso.closeClicked();
        } else {
            aviso.dismissClicked();
        }
    }

    component Linha: Text {
        width: parent.width
        color: Cores.silver
        elide: Text.ElideRight
        wrapMode: Text.Wrap
    }
    component Acao: Text {
        id: acao
        signal clicado
        color: toque.containsMouse ? Cores.icone_branco : Cores.celeste
        font.family: "Cormorant Garamond"
        font.pixelSize: 16
        font.weight: Font.DemiBold
        textFormat: Text.PlainText
        Accessible.role: Accessible.Button
        Accessible.name: text
        MouseArea {
            id: toque
            anchors.fill: parent
            anchors.margins: -5
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: acao.clicado()
        }
    }

    Column {
        id: palavras
        x: 20
        y: 13
        width: Math.round(root.width * 0.72)
        spacing: 1

        Linha {
            text: root.aviso.summary || root.aviso.applicationName
            textFormat: Text.PlainText
            font.family: "Cormorant Garamond"
            font.pixelSize: 21
            font.weight: Font.Medium
            maximumLineCount: 2
            lineHeight: 0.9
            color: Qt.lighter(Cores.silver, 1.15)
        }
        Linha {
            visible: text !== ""
            text: root.aviso.body
            textFormat: Text.StyledText
            linkColor: Cores.celeste
            font.family: "Inter"
            font.pixelSize: 13
            lineHeight: 1.12
            maximumLineCount: 6
            opacity: 0.9
            onLinkActivated: link => Qt.openUrlExternally(link)
        }
        Flow {
            width: parent.width
            topPadding: 6
            spacing: 18
            visible: !root.respondendo && (root.acoes.length > 0 || root.aviso.hasReplyAction)

            Acao {
                visible: root.aviso.hasReplyAction
                text: root.aviso.replyActionLabel || (Qt.locale().name.startsWith("pt") ? "Responder" : "Reply")
                onClicado: root.responder(true)
            }
            Repeater {
                model: root.acoes
                Acao {
                    required property var modelData
                    text: modelData.texto
                    onClicado: root.aviso.actionInvoked(modelData.nome)
                }
            }
        }
        // The answer: Enter sends it, Esc gives up.
        Item {
            visible: root.respondendo
            width: parent.width
            height: 32

            Rectangle {
                anchors.bottom: parent.bottom
                width: parent.width
                height: 1
                color: root.lume
                opacity: 0.6
            }
            TextInput {
                id: resposta
                anchors.fill: parent
                anchors.topMargin: 6
                verticalAlignment: TextInput.AlignVCenter
                clip: true
                color: Cores.silver
                selectionColor: Cores.royal
                font.family: "Inter"
                font.pixelSize: 13
                onAccepted: {
                    if (text.trim() !== "") {
                        root.aviso.replied(text);
                    }
                }
                Keys.onEscapePressed: root.responder(false)
                Text {
                    anchors.fill: parent
                    verticalAlignment: Text.AlignVCenter
                    visible: resposta.text === ""
                    text: root.aviso.replyPlaceholderText
                          || (Qt.locale().name.startsWith("pt") ? "Escreva a resposta" : "Write an answer")
                    color: Cores.silver
                    opacity: 0.45
                    font: resposta.font
                }
            }
        }
    }

    // Who sent it: a photo, if there's one, or the mark of the app.
    Rectangle {
        id: redondo
        anchors.fill: remetente
        radius: width / 2
        visible: false
        layer.enabled: true
        layer.smooth: true
    }
    Kirigami.Icon {
        id: remetente
        readonly property bool retrato: !!root.janela.image
        layer.enabled: retrato
        layer.effect: MultiEffect {
            maskEnabled: true
            maskSource: redondo
            maskThresholdMin: 0.5
            maskSpreadAtMin: 1
        }
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 11
        width: retrato ? 38 : 20
        height: width
        roundToIconSize: false
        source: retrato ? root.janela.image : root.aviso.applicationIconSource || root.aviso.icon
        fallback: "preferences-desktop-notification"
        isMask: !retrato
        color: Cores.silver
        opacity: retrato ? 1 : 0.85
    }

    MouseArea {
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 5
        width: 26
        height: 26
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        opacity: mouse.hovered ? (containsMouse ? 1 : 0.7) : 0
        Behavior on opacity { NumberAnimation { duration: 180 } }
        Accessible.role: Accessible.Button
        Accessible.name: "Fechar"
        onClicked: root.fechar()

        Kirigami.Icon {
            anchors.centerIn: parent
            width: 15
            height: 15
            roundToIconSize: false
            source: "window-close-symbolic"
            isMask: true
            color: Cores.silver
        }
    }

    // How long it still has.
    Rectangle {
        x: root.curva
        anchors.bottom: parent.bottom
        width: (parent.width - 2 * root.curva) * root.resta
        height: 1
        visible: root.conta
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Qt.alpha(Cores.silver, 0.1) }
            GradientStop { position: 1; color: root.lume }
        }
    }
}
