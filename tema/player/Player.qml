// What the mini player looks like. It knows nothing about Plasma: it gets the player object
// ready to use, and that's how the tests can open it and click on it.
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
    // How far the cover's glow spreads sideways and up, to the edge of the panel.
    // 0 no repeat, 1 repeats the list, 2 repeats the track.
    property int repeticao: 0
    // How many apps have music.
    property int fontes: 1
    signal repetir
    signal trocarFonte
    property real folgaX: 0
    property real folgaY: 0
    readonly property bool temMusica: (tocador?.track ?? "") !== ""
    // In microseconds. 0 means no length, like a live stream: some apps then send the biggest
    // number there is. Over a hundred hours is silly for a song, so I ignore it.
    readonly property real duracao: {
        const dita = tocador?.length ?? 0;
        return dita > 0 && dita < 360000000000 ? dita : 0;
    }
    readonly property string capa: tocador?.artUrl ?? ""

    implicitWidth: temMusica ? 460 : 160
    implicitHeight: 92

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

    // The cover, very blurred and dark, gives the panel the light of the music.
    Item {
        id: ambiente
        anchors.fill: parent
        anchors.leftMargin: -root.folgaX
        anchors.rightMargin: -root.folgaX - (root.folgaX > 0 ? 3 : 0)
        anchors.topMargin: -root.folgaY
        anchors.bottomMargin: -root.folgaY
        visible: root.temMusica
        opacity: luz.status === Image.Ready ? 0.5 : 0
        Behavior on opacity { NumberAnimation { duration: 400; easing.type: Easing.OutQuint } }

        Image {
            id: luz
            anchors.fill: parent
            source: root.capa
            sourceSize: Qt.size(64, 64)
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            visible: false
        }
        Rectangle {
            id: molde
            anchors.fill: parent
            radius: 14
            visible: false
            layer.enabled: true
        }
        MultiEffect {
            anchors.fill: parent
            source: luz
            autoPaddingEnabled: false
            blurEnabled: true
            blur: 1
            blurMax: 64
            blurMultiplier: 1.6
            brightness: -0.3
            colorization: 0.6
            colorizationColor: Cores.royal
            maskEnabled: true
            maskSource: molde
        }
    }

    Row {
        anchors.centerIn: parent
        spacing: 10
        visible: !root.temMusica
        opacity: 0.7

        Kirigami.Icon {
            roundToIconSize: false
            anchors.verticalCenter: parent.verticalCenter
            width: 16
            height: 16
            source: "emblem-music-symbolic"
            isMask: true
            color: Cores.celeste
        }
        Linha {
            text: "Silentium"
            font.pixelSize: 14
            font.weight: Font.Light
        }
    }

    // Thin rays coming out of the disc.
    Item {
        anchors.fill: parent
        clip: true
        visible: root.temMusica
        Repeater {
            model: 11
            Rectangle {
                required property int index
                readonly property real grau: -50 + index * 10
                x: root.height / 2
                y: root.height / 2
                width: 330
                height: index % 2 ? 1 : 5
                transformOrigin: Item.Left
                rotation: grau
                antialiasing: true
                opacity: 0.07
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0.12; color: Cores.silver }
                    GradientStop { position: 1; color: "transparent" }
                }
            }
        }
    }

    RowLayout {
        visible: root.temMusica
        anchors.fill: parent
        anchors.rightMargin: 8
        spacing: 16

        Disco {
            Layout.preferredWidth: root.height
            Layout.preferredHeight: root.height
            endereco: root.capa
            fracao: andamento.fracao
            onClicado: root.tocador?.Raise()
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0

            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                Letreiro {
                    Layout.fillWidth: true
                    texto: root.tocador?.track ?? ""
                    tamanho: 15
                    peso: Font.DemiBold
                    andando: mouse.hovered
                }
                // Where the sound comes from. With more than one app playing, a click goes to the
                // next.
                MouseArea {
                    implicitWidth: 18
                    implicitHeight: 18
                    enabled: root.fontes > 1
                    hoverEnabled: true
                    cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                    opacity: enabled && containsMouse ? 1 : 0.7
                    Behavior on opacity { NumberAnimation { duration: 160 } }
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
            Letreiro {
                Layout.fillWidth: true
                texto: [root.tocador?.artist, root.tocador?.album].filter(t => t).join(" · ")
                tamanho: 12
                opacity: 0.7
                andando: mouse.hovered
            }

            Item {
                Layout.fillWidth: true
                Layout.topMargin: 3
                implicitHeight: 34

                Row {
                    anchors.centerIn: parent
                    spacing: 7

                    Botao {
                        anchors.verticalCenter: parent.verticalCenter
                        icone: "media-playlist-shuffle-symbolic"
                        aceso: root.tocador?.shuffle ?? false
                        discreto: true
                        Accessible.name: "Ordem aleatória"
                        enabled: root.tocador?.canControl ?? false
                        onClicked: root.tocador.shuffle = !root.tocador.shuffle
                    }
                    Botao {
                        anchors.verticalCenter: parent.verticalCenter
                        icone: "media-skip-backward-symbolic"
                        Accessible.name: "Faixa anterior"
                        enabled: root.tocador?.canGoPrevious ?? false
                        onClicked: root.tocador.Previous()
                    }
                    Botao {
                        anchors.verticalCenter: parent.verticalCenter
                        icone: root.tocando ? "media-playback-pause-symbolic"
                                            : "media-playback-start-symbolic"
                        Accessible.name: root.tocando ? "Pausar" : "Tocar"
                        principal: true
                        enabled: (root.tocador?.canPlay || root.tocador?.canPause) ?? false
                        onClicked: root.tocador.PlayPause()
                    }
                    Botao {
                        anchors.verticalCenter: parent.verticalCenter
                        icone: "media-skip-forward-symbolic"
                        Accessible.name: "Próxima faixa"
                        enabled: root.tocador?.canGoNext ?? false
                        onClicked: root.tocador.Next()
                    }
                    Botao {
                        anchors.verticalCenter: parent.verticalCenter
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
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                }
            }

            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: 1
                spacing: 9

                Tempo { micros: root.tocador?.position ?? 0 }
                Andamento {
                    id: andamento
                    Layout.fillWidth: true
                    tocador: root.tocador
                }
                Tempo {
                    visible: root.duracao > 0
                    micros: root.duracao
                    horizontalAlignment: Text.AlignRight
                }
            }
        }
    }

    // The mouse wheel changes the volume anywhere on the player.
    WheelHandler {
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
        onWheel: evento => root.mudarVolume(evento.angleDelta.y / 120 * 0.05)
    }

    component Linha: Text {
        color: Cores.silver
        font.family: "Inter Display"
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
        font.pixelSize: 11
        font.features: { "tnum": 1 }
        opacity: 0.6
        Layout.minimumWidth: 26
    }

    // The cover on a disc, inside a ring of ticks. They light up
    // as the song goes on.
    component Disco: Item {
        id: disco
        property string endereco
        property real fracao: 0
        signal clicado

        readonly property int acesos: Math.round(fracao * 60)
        readonly property real miolo: width - 22

        Repeater {
            model: 60
            Item {
                required property int index
                anchors.fill: parent
                rotation: index * 6
                Rectangle {
                    readonly property bool aceso: parent.index < disco.acesos
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: parent.index % 5 ? 2.5 : 0.5
                    width: 1.5
                    height: parent.index % 5 ? 4.5 : 6.5
                    radius: 0.75
                    antialiasing: true
                    color: aceso ? Cores.indicador : Cores.silver
                    opacity: aceso ? 1 : 0.26
                    Behavior on opacity { NumberAnimation { duration: 400 } }
                }
            }
        }

        Rectangle {
            anchors.centerIn: parent
            width: disco.miolo
            height: width
            radius: width / 2
            gradient: Gradient {
                GradientStop { position: 0; color: Cores.imperial }
                GradientStop { position: 1; color: Cores.noite }
            }
            Kirigami.Icon {
                roundToIconSize: false
                anchors.centerIn: parent
                width: parent.width * 0.42
                height: width
                source: "emblem-music-symbolic"
                isMask: true
                color: Cores.celeste
                visible: imagem.status !== Image.Ready
            }
        }

        Image {
            id: imagem
            anchors.centerIn: parent
            width: disco.miolo
            height: width
            source: disco.endereco
            asynchronous: true
            // Much bigger than the space, and the GPU scales it down. No jagged edges that way.
            sourceSize: Qt.size(512, 512)
            mipmap: true
            fillMode: Image.PreserveAspectCrop
            visible: false
        }
        Rectangle {
            id: recorte
            anchors.fill: imagem
            radius: width / 2
            visible: false
            layer.enabled: true
            layer.smooth: true
        }
        MultiEffect {
            anchors.fill: imagem
            source: imagem
            maskEnabled: true
            maskSource: recorte
            maskThresholdMin: 0.5
            maskSpreadAtMin: 1
            autoPaddingEnabled: false
            opacity: imagem.status === Image.Ready ? 1 : 0
            scale: toque.containsMouse ? 1.03 : 1
            Behavior on opacity { NumberAnimation { duration: 300; easing.type: Easing.OutQuint } }
            Behavior on scale { NumberAnimation { duration: 220; easing.type: Easing.OutQuint } }
        }
        Rectangle {
            anchors.fill: imagem
            radius: width / 2
            color: "transparent"
            border.width: 1
            border.color: Cores.silver
            opacity: toque.containsMouse ? 0.6 : 0.3
            Behavior on opacity { NumberAnimation { duration: 180 } }
        }

        MouseArea {
            id: toque
            anchors.fill: imagem
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            Accessible.role: Accessible.Button
            Accessible.name: "Abrir o programa de música"
            onClicked: disco.clicado()
        }
    }

    // The volume: the symbol, which mutes on click, and a slider that appears with the mouse.
    component Volume: Item {
        id: volume
        readonly property real valor: root.tocador?.volume ?? 0
        readonly property bool aberto: sobre.hovered || arrasto.pressed
        property real antes: 0.5

        implicitWidth: 70
        implicitHeight: 28
        visible: root.tocador?.canControl ?? false

        HoverHandler { id: sobre }

        MouseArea {
            id: arrasto
            anchors.left: parent.left
            anchors.right: emudecer.left
            anchors.rightMargin: 4
            height: parent.height
            opacity: volume.aberto ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 180; easing.type: Easing.OutQuint } }
            Accessible.role: Accessible.Slider
            Accessible.name: "Volume"
            function levar(x) {
                root.tocador.volume = Math.min(1, Math.max(0, x / width));
            }
            onPressed: evento => levar(evento.x)
            onPositionChanged: evento => levar(evento.x)

            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width
                height: 3
                radius: 1.5
                color: Cores.silver
                opacity: 0.2
            }
            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width * Math.min(1, volume.valor)
                height: 3
                radius: 1.5
                color: Cores.indicador
            }
        }
        Botao {
            id: emudecer
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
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
    }

    // The progress. The click area is taller than the line, or nobody would ever hit it.
    component Andamento: Item {
        id: andamento
        property var tocador
        readonly property real fracao: root.duracao > 0
            ? Math.min(1, Math.max(0, tocador.position / root.duracao)) : 0
        readonly property bool pode: (tocador?.canSeek ?? false) && root.duracao > 0
        opacity: root.duracao > 0 ? 1 : 0 // disappears, but keeps its place

        implicitHeight: 14

        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width
            height: 3
            radius: 1.5
            color: Cores.silver
            opacity: 0.2
        }
        Rectangle {
            id: feito
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width * andamento.fracao
            height: 3
            radius: 1.5
            color: Cores.indicador
            Behavior on width { NumberAnimation { duration: 300; easing.type: Easing.OutQuint } }
        }
        // A little star marks the spot when the mouse gets there.
        Shape {
            anchors.verticalCenter: parent.verticalCenter
            x: feito.width - 7
            width: 14
            height: 14
            preferredRendererType: Shape.CurveRenderer
            scale: ajuste.containsMouse && andamento.pode ? 1 : 0
            Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutQuint } }
            ShapePath {
                strokeWidth: -1
                fillColor: Cores.silver
                PathSvg { path: "M7 0Q7.9 6.1 14 7Q7.9 7.9 7 14Q6.1 7.9 0 7Q6.1 6.1 7 0Z" }
            }
        }

        MouseArea {
            id: ajuste
            anchors.fill: parent
            hoverEnabled: true
            enabled: andamento.pode
            cursorShape: Qt.PointingHandCursor
            onClicked: evento => {
                andamento.tocador.position = evento.x / width * root.duracao;
            }
        }
    }

    component Botao: MouseArea {
        id: botao
        property string icone
        property bool principal: false
        property bool discreto: false
        // When on, the symbol turns blue and gets a dot underneath.
        property bool aceso: false

        implicitWidth: principal ? 34 : 28
        implicitHeight: implicitWidth
        hoverEnabled: true
        activeFocusOnTab: true
        opacity: enabled ? 1 : 0.35
        scale: pressed ? 0.92 : 1
        Behavior on scale { NumberAnimation { duration: 140; easing.type: Easing.OutQuint } }
        Accessible.role: Accessible.Button
        Keys.onSpacePressed: clicked(null)
        Keys.onReturnPressed: clicked(null)

        // The main one is a light disc with a dark symbol. The others just light up.
        Rectangle {
            anchors.fill: parent
            radius: width / 2
            color: Cores.silver
            opacity: botao.principal ? (botao.containsMouse ? 1 : 0.92)
                                     : (botao.containsMouse ? 0.14 : 0)
            border.width: botao.activeFocus ? 2 : 0
            border.color: Cores.indicador
            Behavior on opacity { NumberAnimation { duration: 180; easing.type: Easing.OutQuint } }
        }
        Kirigami.Icon {
            roundToIconSize: false
            anchors.centerIn: parent
            width: botao.principal ? 18 : botao.discreto ? 15 : 17
            height: width
            source: botao.icone
            isMask: true
            color: botao.principal ? Cores.void_ : botao.aceso ? Cores.indicador : Cores.silver
            opacity: botao.discreto && !botao.aceso && !botao.containsMouse ? 0.6 : 1
            Behavior on opacity { NumberAnimation { duration: 160 } }
        }
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 1
            width: 3
            height: 3
            radius: 1.5
            color: Cores.indicador
            visible: botao.aceso
        }
    }
}
