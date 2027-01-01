// What the mini player looks like. It knows nothing about Plasma: it gets the player object
// ready to use, and that's how the tests can open it and click on it.
// There's no frame and no little cover in a corner: the cover is the player. It's a painting in
// a dark room, and a light crosses it slowly, as the song goes on. Paused, the light goes out.
import QtQuick
import QtQuick.Effects
import QtQuick.Layouts
import QtQuick.Shapes
import org.kde.kirigami as Kirigami
import "cores.js" as Cores

Item {
    id: root

    // The player, just as Plasma's Mpris2Model delivers it.
    property var tocador
    property bool tocando: false
    // 0 no repeat, 1 repeats the list, 2 repeats the track.
    property int repeticao: 0
    // How many apps have music.
    property int fontes: 1
    signal repetir
    signal trocarFonte
    readonly property bool temMusica: (tocador?.track ?? "") !== ""
    // In microseconds. 0 means no length, like a live stream: some apps then send the biggest
    // number there is. Over a hundred hours is silly for a song, so I ignore it.
    readonly property real duracao: {
        const dita = tocador?.length ?? 0;
        return dita > 0 && dita < 360000000000 ? dita : 0;
    }
    readonly property string capa: tocador?.artUrl ?? ""

    // Every measure here is for a height of 84, and follows the height of the panel.
    readonly property real u: (height > 0 ? height : implicitHeight) / 84
    implicitWidth: Math.round(450 * u)
    implicitHeight: 84
    clip: true

    readonly property real fracao: duracao > 0
        ? Math.min(1, Math.max(0, (tocador?.position ?? 0) / duracao)) : 0
    readonly property real curva: 10 * u
    // the color of the light, a little warm
    readonly property color lume: Qt.lighter(Qt.tint(Cores.silver, Qt.alpha(Cores.ouro, 0.25)), 1.2)
    readonly property color treva: Qt.darker(Cores.void_, 1.7)
    // The buttons come up when the mouse is here, or when you get to them with Tab.
    property int focados: 0
    readonly property bool perto: mouse.hovered || focados > 0 || andamento.levando

    function mudarVolume(quanto) {
        if (tocador?.canControl) {
            tocador.volume = Math.min(1, Math.max(0, tocador.volume + quanto));
        }
    }

    HoverHandler {
        id: mouse
        onHoveredChanged: root.tocador?.updatePosition()
    }

    // The panel only shows with the mouse on it. Hidden, nothing runs.
    Timer {
        interval: 1000
        repeat: true
        running: mouse.hovered && root.tocando
        onTriggered: root.tocador?.updatePosition()
    }

    Rectangle {
        id: cantos
        anchors.fill: parent
        radius: root.curva
        visible: false
        layer.enabled: true
        layer.smooth: true
    }

    // ---------------------------------------------------------------- the painting
    Item {
        id: quadro
        anchors.fill: parent
        visible: root.temMusica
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
        Item {
            id: tela
            // Without a cover, or if it doesn't open: the angels from the dome of the church.
            readonly property Image imagem: capa.status === Image.Ready ? capa : semCapa
            readonly property real alto: Math.max(root.height, width * imagem.implicitHeight
                                                  / Math.max(1, imagem.implicitWidth))
            // The view comes down the painting during the song, from the top third on.
            readonly property real descida: root.duracao > 0 ? 0.38 + 0.2 * luz.onde : 0.45
            x: root.width * 0.3
            width: root.width - x
            height: alto
            y: -(alto - root.height) * descida

            component Pintura: Image {
                anchors.fill: parent
                asynchronous: true
                sourceSize.width: 1024 // twice the space, and the GPU scales it down
                mipmap: true
                fillMode: Image.PreserveAspectCrop
                visible: false
            }
            Pintura { id: capa; source: root.capa }
            Pintura { id: semCapa; source: "sem_capa.webp" }

            MultiEffect {
                anchors.fill: parent
                source: tela.imagem
                autoPaddingEnabled: false
                saturation: -0.3
                contrast: 0.12
                brightness: 0.02
                opacity: tela.imagem.status === Image.Ready ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 600; easing.type: Easing.InOutSine } }
            }
        }

        // The dark, with a hole where the light is.
        Shape {
            id: luz
            property real onde: root.fracao
            Behavior on onde { NumberAnimation { duration: 1400; easing.type: Easing.InOutSine } }
            readonly property real raio: 104
            x: root.width * (0.5 + 0.4 * onde) - width / 2
            y: root.height * 0.46 - height / 2
            width: 3000
            height: 1200
            opacity: root.tocando ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 900; easing.type: Easing.InOutSine } }
            transform: Scale {
                origin.x: 1500
                origin.y: 600
                xScale: 1.5 * root.u
                yScale: root.u
            }
            ShapePath {
                strokeWidth: -1
                fillGradient: RadialGradient {
                    centerX: 1500
                    centerY: 600
                    focalX: 1500
                    focalY: 600
                    centerRadius: luz.raio
                    GradientStop { position: 0; color: Qt.alpha(root.treva, 0) }
                    GradientStop { position: 0.22; color: Qt.alpha(root.treva, 0.1) }
                    GradientStop { position: 0.48; color: Qt.alpha(root.treva, 0.48) }
                    GradientStop { position: 0.75; color: Qt.alpha(root.treva, 0.82) }
                    GradientStop { position: 1; color: Qt.alpha(root.treva, 0.92) }
                }
                PathSvg { path: "M0 0H3000V1200H0Z" }
            }
        }
        Rectangle {
            anchors.fill: parent
            color: root.treva
            opacity: 0.86 * (1 - luz.opacity)
        }
        // A bit of cold blue, so every cover lives in the same night.
        Rectangle {
            anchors.fill: parent
            color: Cores.imperial
            opacity: 0.1
        }
        // The side with the words is always dark, whatever the cover is.
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.3; color: root.treva }
                GradientStop { position: 0.42; color: Qt.alpha(root.treva, 0.78) }
                GradientStop { position: 0.66; color: Qt.alpha(root.treva, 0) }
            }
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.55; color: Qt.alpha(root.treva, 0) }
                GradientStop { position: 1; color: Qt.alpha(root.treva, 0.7) }
            }
        }
        Image {
            anchors.fill: parent
            source: "grao.webp"
            fillMode: Image.Tile
            opacity: 0.045
        }
        Rectangle {
            anchors.fill: parent
            radius: root.curva
            color: "transparent"
            border.width: 1
            border.color: Qt.alpha(Cores.silver, 0.13)
        }

        MouseArea {
            objectName: "pintura"
            x: root.width * 0.55
            width: root.width - x
            height: 46 * root.u // not down by the progress, where a miss would open the app
            cursorShape: Qt.PointingHandCursor
            Accessible.role: Accessible.Button
            Accessible.name: "Abrir o programa de música"
            onClicked: root.tocador?.Raise()
        }
    }

    // ---------------------------------------------------------------- the words
    // In the middle while nobody is here. They move up to make room for the buttons.
    Item {
        visible: root.temMusica
        x: 20 * root.u
        y: (root.perto ? 7 : 20) * root.u
        Behavior on y { NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
        width: 212 * root.u
        opacity: root.tocando ? 1 : 0.6
        Behavior on opacity { NumberAnimation { duration: 900; easing.type: Easing.InOutSine } }

        Letreiro {
            id: titulo
            width: parent.width
            texto: root.tocador?.track ?? ""
            tamanho: 23 * root.u
            peso: Font.Medium
            andando: mouse.hovered
        }
        Letreiro {
            anchors.top: titulo.bottom
            anchors.topMargin: -1 * root.u
            width: parent.width
            texto: [root.tocador?.artist, root.tocador?.album].filter(t => t).join(", ")
            tamanho: 14 * root.u
            peso: Font.Medium
            opacity: 0.6
            andando: mouse.hovered
        }
    }

    // ---------------------------------------------------------------- the buttons
    component Surge: Item {
        visible: root.temMusica
        opacity: root.perto ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 320; easing.type: Easing.InOutSine } }
    }
    Surge {
        x: 13 * root.u
        y: 50 * root.u
        height: 26 * root.u

        Row {
            id: botoes
            height: parent.height
            spacing: 1 * root.u

            Botao {
                icone: "media-skip-backward-symbolic"
                Accessible.name: "Faixa anterior"
                enabled: root.tocador?.canGoPrevious ?? false
                onClicked: root.tocador.Previous()
            }
            Botao {
                icone: root.tocando ? "media-playback-pause-symbolic" : "media-playback-start-symbolic"
                Accessible.name: root.tocando ? "Pausar" : "Tocar"
                principal: true
                enabled: (root.tocador?.canPlay || root.tocador?.canPause) ?? false
                onClicked: root.tocador.PlayPause()
            }
            Botao {
                icone: "media-skip-forward-symbolic"
                Accessible.name: "Próxima faixa"
                enabled: root.tocador?.canGoNext ?? false
                onClicked: root.tocador.Next()
            }
            Item { width: 5 * root.u; height: 1 }
            Botao {
                icone: "media-playlist-shuffle-symbolic"
                aceso: root.tocador?.shuffle ?? false
                discreto: true
                Accessible.name: "Ordem aleatória"
                enabled: root.tocador?.canControl ?? false
                onClicked: root.tocador.shuffle = !root.tocador.shuffle
            }
            Botao {
                icone: root.repeticao === 2 ? "media-playlist-repeat-song-symbolic"
                                            : "media-playlist-repeat-symbolic"
                aceso: root.repeticao > 0
                discreto: true
                Accessible.name: "Repetir"
                enabled: root.tocador?.canControl ?? false
                onClicked: root.repetir()
            }
        }
        Volume {
            anchors.left: botoes.right
            anchors.leftMargin: 8 * root.u
            height: parent.height
        }
    }
    // With more than one app playing: where the sound comes from. A click goes to the next.
    Surge {
        anchors.right: parent.right
        anchors.rightMargin: 10 * root.u
        y: 9 * root.u
        width: 16 * root.u
        height: width

        MouseArea {
            objectName: "fonte"
            anchors.fill: parent
            visible: root.fontes > 1
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            opacity: containsMouse ? 1 : 0.6
            Accessible.role: Accessible.Button
            Accessible.name: "Trocar de programa: " + (root.tocador?.identity ?? "")
            onClicked: root.trocarFonte()

            Kirigami.Icon {
                roundToIconSize: false
                anchors.fill: parent
                source: root.tocador?.iconName ?? ""
            }
        }
    }
    // The progress, well inside the player: on the edge, the mouse slipped out and the panel
    // closed before the click.
    Surge {
        x: 252 * root.u
        y: 50 * root.u
        width: root.width - x - 15 * root.u
        height: 26 * root.u

        RowLayout {
            anchors.fill: parent
            spacing: 8 * root.u

            Tempo { micros: andamento.levando ? andamento.destino * root.duracao : root.tocador?.position ?? 0 }
            Andamento {
                id: andamento
                Layout.fillWidth: true
                Layout.fillHeight: true
                tocador: root.tocador
            }
            Tempo {
                visible: root.duracao > 0
                micros: root.duracao
            }
        }
    }
    // With nobody here, only a thread of light on the floor says how far the song is.
    Rectangle {
        visible: root.temMusica && root.duracao > 0
        x: root.curva
        anchors.bottom: parent.bottom
        width: (root.width - 2 * root.curva) * root.fracao
        height: 1
        opacity: root.perto ? 0 : root.tocando ? 1 : 0.45
        Behavior on opacity { NumberAnimation { duration: 320; easing.type: Easing.InOutSine } }
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Qt.alpha(Cores.silver, 0.12) }
            GradientStop { position: 1; color: root.lume }
        }
    }

    // The mouse wheel changes the volume anywhere on the player.
    WheelHandler {
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
        onWheel: evento => root.mudarVolume(evento.angleDelta.y / 120 * 0.05)
    }

    component Linha: Text {
        color: Cores.silver
        font.family: "Cormorant Garamond"
        elide: Text.ElideRight
        textFormat: Text.PlainText
        maximumLineCount: 1
    }

    // A line that, if it doesn't fit, scrolls slowly in a loop, fading at the ends. Only moves
    // while the player is visible, and starts over when the song changes.
    component Letreiro: Item {
        id: letreiro
        property string texto
        property int tamanho
        property int peso: Font.Normal
        property bool andando: false
        readonly property bool sobra: escrito.implicitWidth > width + 0.5
        readonly property real volta: escrito.implicitWidth + 44

        implicitHeight: escrito.implicitHeight
        onTextoChanged: recomecar()
        onSobraChanged: recomecar()
        onAndandoChanged: recomecar()

        function recomecar() {
            passeio.stop();
            fita.x = 0;
            if (sobra && andando) {
                passeio.start();
            }
        }

        Item {
            id: janela
            anchors.fill: parent
            clip: true
            visible: !letreiro.sobra
            layer.enabled: letreiro.sobra

            Row {
                id: fita
                spacing: 44
                Linha {
                    id: escrito
                    text: letreiro.texto
                    elide: Text.ElideNone
                    font.pixelSize: letreiro.tamanho
                    font.weight: letreiro.peso
                }
                Linha {
                    text: letreiro.texto
                    visible: letreiro.sobra
                    elide: Text.ElideNone
                    font: escrito.font
                }
            }
        }
        Rectangle {
            id: pontas
            anchors.fill: parent
            visible: false
            layer.enabled: true
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: fita.x < 0 ? "transparent" : "black" }
                GradientStop { position: 0.05; color: "black" }
                GradientStop { position: 0.9; color: "black" }
                GradientStop { position: 1; color: "transparent" }
            }
        }
        MultiEffect {
            anchors.fill: parent
            visible: letreiro.sobra
            source: janela
            maskEnabled: true
            maskSource: pontas
            maskSpreadAtMin: 1
            maskThresholdMin: 0.5
            autoPaddingEnabled: false
        }

        SequentialAnimation {
            id: passeio
            loops: Animation.Infinite
            PauseAnimation { duration: 1800 }
            NumberAnimation {
                target: fita
                property: "x"
                from: 0
                to: -letreiro.volta
                duration: letreiro.volta * 28 // around 36 px per second
                easing.type: Easing.InOutSine
            }
        }
    }

    component Tempo: Linha {
        property real micros
        readonly property real segundos: Math.max(0, Math.floor(micros / 1000000))
        readonly property real horas: Math.floor(segundos / 3600)
        readonly property real minutos: Math.floor(segundos / 60) % 60
        text: (horas ? horas + ":" + String(minutos).padStart(2, "0") : minutos)
            + ":" + String(segundos % 60).padStart(2, "0")
        font.pixelSize: 12.5 * root.u
        font.weight: Font.Medium
        // numbers that are all the same height and width, so the text doesn't wobble
        font.features: { "tnum": 1, "lnum": 1 }
        opacity: 0.6
    }

    // The volume: the symbol, which mutes on click, and a thin line.
    component Volume: Item {
        id: volume
        readonly property real valor: Math.min(1, root.tocador?.volume ?? 0)
        property real antes: 0.5

        width: 70 * root.u
        visible: root.tocador?.canControl ?? false

        Botao {
            id: emudecer
            discreto: true
            icone: volume.valor <= 0 ? "audio-volume-muted-symbolic"
                 : volume.valor < 0.5 ? "audio-volume-low-symbolic" : "audio-volume-high-symbolic"
            Accessible.name: volume.valor > 0 ? "Emudecer" : "Voltar o som"
            onClicked: {
                if (volume.valor > 0) {
                    volume.antes = volume.valor;
                    root.tocador.volume = 0;
                } else {
                    root.tocador.volume = volume.antes;
                }
            }
        }
        MouseArea {
            id: arrasto
            anchors.left: emudecer.right
            anchors.leftMargin: 2 * root.u
            anchors.right: parent.right
            height: parent.height
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            Accessible.role: Accessible.Slider
            Accessible.name: "Volume"
            function levar(x) {
                root.tocador.volume = Math.min(1, Math.max(0, x / width));
            }
            onPressed: evento => levar(evento.x)
            onPositionChanged: evento => {
                if (pressed) {
                    levar(evento.x);
                }
            }

            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width
                height: 1
                color: Cores.silver
                opacity: 0.25
            }
            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width * volume.valor
                height: arrasto.containsMouse || arrasto.pressed ? 3 : 2
                color: Cores.silver
                opacity: 0.85
            }
        }
    }

    // The progress. Click or drag: the song only jumps when you let go. The click area is as tall
    // as the buttons, much more than the line.
    component Andamento: Item {
        id: barra
        property var tocador
        readonly property real fracao: root.fracao
        readonly property bool pode: (tocador?.canSeek ?? false) && root.duracao > 0
        readonly property bool levando: ajuste.pressed
        property real destino: 0
        readonly property real onde: levando ? destino : fracao
        opacity: root.duracao > 0 ? 1 : 0

        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width
            height: 1
            color: Cores.silver
            opacity: 0.3
        }
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width * barra.onde
            height: ajuste.containsMouse || barra.levando ? 3 : 2
            Behavior on width { enabled: !barra.levando; NumberAnimation { duration: 300; easing.type: Easing.OutQuint } }
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Qt.alpha(Cores.silver, 0.45) }
                GradientStop { position: 1; color: root.lume }
            }
        }
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            x: parent.width * barra.onde - width / 2
            width: 8 * root.u
            height: width
            radius: width / 2
            color: root.lume
            scale: ajuste.containsMouse || barra.levando ? 1 : 0
            Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutQuint } }
        }

        MouseArea {
            id: ajuste
            objectName: "andamento"
            anchors.fill: parent
            hoverEnabled: true
            preventStealing: true
            enabled: barra.pode
            cursorShape: Qt.PointingHandCursor
            Accessible.role: Accessible.Slider
            Accessible.name: "Andamento da música"
            function mirar(x) {
                barra.destino = Math.min(1, Math.max(0, x / width));
            }
            onPressed: evento => mirar(evento.x)
            onPositionChanged: evento => {
                if (pressed) {
                    mirar(evento.x);
                }
            }
            onReleased: barra.tocador.position = barra.destino * root.duracao
        }
    }

    // Only the symbol. It gets the light when the mouse is there.
    component Botao: MouseArea {
        id: botao
        property string icone
        property bool principal: false
        property bool discreto: false
        // When on, the symbol turns blue.
        property bool aceso: false

        implicitWidth: (principal ? 31 : 25) * root.u
        implicitHeight: 26 * root.u
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        activeFocusOnTab: true
        onActiveFocusChanged: root.focados += activeFocus ? 1 : -1
        opacity: enabled ? 1 : 0.35
        scale: pressed ? 0.92 : 1
        Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutQuint } }
        Accessible.role: Accessible.Button
        Keys.onSpacePressed: clicked(null)
        Keys.onReturnPressed: clicked(null)

        Rectangle {
            anchors.fill: parent
            color: "transparent"
            border.width: 1
            border.color: Cores.silver
            opacity: 0.6
            visible: botao.activeFocus
        }
        Kirigami.Icon {
            roundToIconSize: false
            anchors.centerIn: parent
            width: Math.round((botao.principal ? 21 : botao.discreto ? 13 : 15) * root.u)
            height: width
            source: botao.icone
            isMask: true
            color: botao.aceso ? Cores.celeste : Cores.silver
            opacity: botao.containsMouse || botao.principal ? 1 : botao.aceso ? 0.9 : botao.discreto ? 0.45 : 0.75
            Behavior on opacity { NumberAnimation { duration: 180 } }
        }
    }
}
