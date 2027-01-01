import QtQuick
import QtQuick.Effects
import "cores.js" as Cores
import "data_sem_ano.js" as Data
import "horas_canonicas.js" as Horas
import "textos.js" as Textos

// The login screen (SDDM). At rest it's the lock screen: the church, with the time inside the
// altar's arch. Touch anything and the church steps back, and the way in shows up: your photo
// inside a rosary, where each letter of the password lights one bead.
//
// CAREFUL: this is the door to the system. It only imports what comes with Qt itself, so it
// doesn't break when Plasma changes. If it fails anyway, SDDM opens its own plain screen.
Rectangle {
    id: root

    width: 1920
    height: 1080
    color: Cores.void_

    readonly property real escala: Math.max(width / 1920, height / 1080)
    // What can't be cut off on narrow screens follows the smaller side.
    readonly property real u: Math.min(width / 1920, height / 1080) * (width < height ? 1.5 : 1)
    // Other monitors only get the church and the time.
    readonly property bool principal: typeof primaryScreen === "undefined" || primaryScreen
    readonly property var dizer: Textos.em(Qt.locale().name)

    property bool aberta: false      // the form is showing
    property bool entrando: false    // the password was sent
    property bool erro: false
    property string aviso: ""
    property bool acesa: false       // the light has arrived, right after opening

    property int usuario: Math.max(0, userModel.lastIndex)
    property int sessao: Math.max(0, sessionModel.lastIndex)
    // With no list of people, or an incomplete one, you type the name.
    readonly property bool digitaNome: usuario >= pessoas.count
    readonly property int vagas: pessoas.count + (userModel.containsAllUsers && pessoas.count > 0 ? 0 : 1)
    readonly property var pessoa: digitaNome ? null : pessoas.itemAt(usuario)

    function abrir() {
        if (!principal || entrando) return;
        aberta = true;
        descanso.restart();
        (digitaNome && nomeDigitado.text === "" ? nomeDigitado : senha).forceActiveFocus();
    }

    function fechar() {
        senha.text = "";
        sessoes.aberto = false;
        erro = false;
        aviso = "";
        aberta = false;
        atento.forceActiveFocus();
    }

    function entrar() {
        const nome = digitaNome ? nomeDigitado.text.trim() : pessoa.nome;
        if (entrando || nome === "") return;
        erro = false;
        aviso = "";
        entrando = true;
        sddm.login(nome, senha.text, sessao);
    }

    function trocarPessoa(passo) {
        usuario = (usuario + passo + vagas) % vagas;
        senha.text = "";
        erro = false;
        abrir();
    }

    Component.onCompleted: {
        // Nobody has logged in here yet, so SDDM just points at the first session of the list,
        // and that can be another desktop. This is a Plasma theme: start with Plasma.
        if (userModel.lastUser === "") {
            for (let i = 0; i < nomes.count; i++) {
                if (nomes.itemAt(i).titulo.startsWith("Plasma")) {
                    sessao = i;
                    break;
                }
            }
        }
        acesa = true;
        atento.forceActiveFocus();
    }

    // At rest, this is who hears the keyboard: a hidden field can't. Any key opens the form,
    // and if it's a letter, it's already the first one of the password.
    Item {
        id: atento
        focus: true
        Keys.onPressed: event => {
            event.accepted = true;
            root.abrir();
            const letra = event.text;
            if (root.aberta && !root.digitaNome && letra.length > 0 && letra > " " && letra !== "\x7f"
                    && !(event.modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier))) {
                senha.insert(senha.length, letra);
            }
        }
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            root.entrando = false;
            senha.text = "";
            root.erro = true;
            root.aviso = root.dizer.errada;
            tremor.restart();
            root.abrir();
        }
        function onLoginSucceeded() {
            cortina.opacity = 1;
        }
        function onInformationMessage(message) {
            root.aviso = message;
        }
    }

    // People as plain objects: SDDM's model only hands its data to delegates.
    Repeater {
        id: pessoas
        model: userModel
        Item {
            required property var model
            readonly property string nome: model.name ?? ""
            readonly property string apelido: {
                const n = (model.realName ?? "") !== "" ? model.realName : nome;
                return n.charAt(0).toUpperCase() + n.slice(1);
            }
            readonly property url foto: model.icon ?? ""
        }
    }

    // ---------------------------------------------------------------- the church
    property date agora: new Date()
    readonly property var hora: Horas.estado(agora.getHours() * 60 + agora.getMinutes())
    readonly property string horaAtual: hora.para

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: {
            const a = new Date();
            if (a.getMinutes() !== root.agora.getMinutes() || a.getHours() !== root.agora.getHours()) root.agora = a;
        }
    }

    Item {
        id: cena
        anchors.fill: parent
        opacity: root.acesa ? 1 : 0
        scale: root.aberta ? 1.05 : 1
        transformOrigin: Item.Center
        Behavior on opacity { NumberAnimation { duration: 1600; easing.type: Easing.InOutQuad } }
        Behavior on scale { NumberAnimation { duration: 1100; easing.type: Easing.OutCubic } }

        Image {
            id: igreja
            anchors.centerIn: parent
            width: 1920 * root.escala
            height: 1080 * root.escala
            source: "igreja.webp"
        }

        // The same church out of focus. Only its opacity moves, so the blur is made just once.
        MultiEffect {
            anchors.fill: igreja
            source: igreja
            blurEnabled: true
            blur: 1
            blurMax: 40
            autoPaddingEnabled: false
            brightness: 0.02
            opacity: root.aberta ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: 800; easing.type: Easing.InOutQuad } }
        }

        // The light from the dome breathes, very slowly.
        Image {
            id: luz
            readonly property real lado: 1100 * root.escala
            x: igreja.x + 965 * root.escala - lado / 2
            y: igreja.y + 120 * root.escala - lado / 2
            width: lado
            height: lado
            source: "luz.png"
            opacity: 0.25
            SequentialAnimation on opacity {
                loops: Animation.Infinite
                running: root.visible
                NumberAnimation { to: 0.6; duration: 6000; easing.type: Easing.InOutSine }
                NumberAnimation { to: 0.25; duration: 7000; easing.type: Easing.InOutSine }
            }
        }

        // Dust in that light.
        Repeater {
            model: 26
            Rectangle {
                id: grao
                required property int index
                readonly property real a: (index * 0.618034) % 1
                readonly property real b: (index * 0.754878) % 1
                property real passo: 0
                width: (1.2 + 1.6 * b) * root.escala
                height: width
                radius: width / 2
                color: index % 3 ? Cores.celeste : Cores.ouro
                x: root.width / 2 + ((a - 0.5) * 620 + 26 * Math.sin(6.28 * (passo + b))) * root.escala
                y: igreja.y + (760 - 700 * ((passo + b) % 1)) * root.escala
                opacity: 0.42 * Math.sin(Math.PI * ((passo + b) % 1)) * (0.4 + 0.6 * a)
                NumberAnimation on passo {
                    from: 0; to: 1
                    loops: Animation.Infinite
                    duration: 26000 + 22000 * grao.a
                }
            }
        }
    }

    // A column of shade behind the form, so it reads well and the church keeps its colors.
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Qt.alpha(Cores.void_, 0.5) }
            GradientStop { position: 0.22; color: Qt.alpha(Cores.void_, 0.12) }
            GradientStop { position: 0.5; color: Qt.alpha(Cores.void_, 0.62) }
            GradientStop { position: 0.78; color: Qt.alpha(Cores.void_, 0.12) }
            GradientStop { position: 1; color: Qt.alpha(Cores.void_, 0.5) }
        }
        opacity: root.aberta ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 800; easing.type: Easing.InOutQuad } }
    }

    // ---------------------------------------------------------------- touching anything opens it
    MouseArea {
        id: fundo
        property point ultimo: Qt.point(-1, -1)
        anchors.fill: parent
        hoverEnabled: true
        onClicked: sessoes.aberto ? sessoes.aberto = false : root.abrir()
        // The first event is just the cursor showing up, not someone moving the mouse.
        onPositionChanged: mouse => {
            if (ultimo.x >= 0 && Math.hypot(mouse.x - ultimo.x, mouse.y - ultimo.y) > 24) root.abrir();
            if (ultimo.x < 0) ultimo = Qt.point(mouse.x, mouse.y);
            if (root.aberta) descanso.restart();
        }
    }

    // Left alone with nothing typed, it goes back to being just the church.
    Timer {
        id: descanso
        interval: 45000
        onTriggered: {
            if (root.entrando || senha.text !== "" || nomeDigitado.activeFocus) return;
            fundo.ultimo = Qt.point(-1, -1);
            root.fechar();
        }
    }

    component Letra: Text {
        color: Cores.silver
        textFormat: Text.PlainText
        font.family: "Inter Display"
    }
    component Serifa: Text {
        color: Cores.silver
        textFormat: Text.PlainText
        font.family: "Cormorant Garamond"
        font.italic: true
    }

    // ---------------------------------------------------------------- the clock
    // At rest, the numbers sit inside the arch. With the form up, they rise to the dome.
    Item {
        id: relogio
        readonly property string inteira: root.agora.toLocaleTimeString(Qt.locale(), Locale.ShortFormat)
        readonly property string turno: [Qt.locale().amText, Qt.locale().pmText].find(t => t !== "" && inteira.includes(t)) ?? ""
        readonly property real repouso: root.height / 2 + (645 - 540) * root.escala
        readonly property real subida: root.height / 2 - 318 * root.u
        property real k: root.aberta ? 1 : 0
        Behavior on k { NumberAnimation { duration: 950; easing.type: Easing.InOutCubic } }
        x: root.width / 2
        y: repouso + (subida - repouso) * k
        opacity: root.acesa ? 1 : 0
        Behavior on opacity { SequentialAnimation { PauseAnimation { duration: 700 } NumberAnimation { duration: 1200; easing.type: Easing.InOutQuad } } }

        Letra {
            id: numeros
            x: -(width + (turno.text === "" ? 0 : turno.width + 7 * root.escala)) / 2
            y: -baselineOffset
            font.pixelSize: Math.round(84 * root.escala)
            font.weight: Font.Light
            font.features: ({ "tnum": 1 })
            text: relogio.inteira.replace(relogio.turno, "").trim()
        }
        Letra {
            id: turno
            anchors.left: numeros.right
            anchors.leftMargin: 7 * root.escala
            y: -baselineOffset
            font.pixelSize: Math.round(19 * root.escala)
            opacity: 0.8
            text: relogio.turno
        }
        Letra {
            x: -width / 2
            y: 31 * root.escala - baselineOffset
            font.pixelSize: Math.round(17 * root.escala)
            opacity: 0.85
            text: root.agora.toLocaleDateString(Qt.locale(), Data.semAno(Qt.locale().dateFormat(Locale.LongFormat)))
        }
    }

    // ---------------------------------------------------------------- the way in
    Item {
        id: entrada
        visible: root.principal && (root.aberta || opacity > 0)
        enabled: root.aberta
        width: 460 * root.u
        height: 470 * root.u
        x: (root.width - width) / 2 + tremor.desvio
        y: root.height / 2 - 218 * root.u + 26 * root.u * (1 - chegada)
        property real chegada: root.aberta ? 1 : 0
        opacity: chegada
        Behavior on chegada { NumberAnimation { duration: 800; easing.type: Easing.OutCubic } }

        SequentialAnimation {
            id: tremor
            property real desvio: 0
            NumberAnimation { target: tremor; property: "desvio"; to: -11 * root.u; duration: 60; easing.type: Easing.OutQuad }
            NumberAnimation { target: tremor; property: "desvio"; to: 9 * root.u; duration: 100; easing.type: Easing.InOutQuad }
            NumberAnimation { target: tremor; property: "desvio"; to: -5 * root.u; duration: 100; easing.type: Easing.InOutQuad }
            NumberAnimation { target: tremor; property: "desvio"; to: 0; duration: 120; easing.type: Easing.OutQuad }
        }

        // The rosary: five decades of small beads, a big one before each, and the cross below.
        Item {
            id: terco
            readonly property real raio: 104 * root.u
            readonly property int contas: 55
            // How many are lit. Waiting for an answer, the light walks around by itself.
            readonly property int acesas: Math.min(contas, senha.length)
            property real volta: 0
            width: raio * 2
            height: raio * 2
            anchors.horizontalCenter: parent.horizontalCenter
            y: 6 * root.u

            NumberAnimation on volta {
                running: root.entrando
                from: 0; to: 1
                duration: 1900
                loops: Animation.Infinite
            }

            Repeater {
                model: terco.contas
                Rectangle {
                    id: conta
                    required property int index
                    readonly property bool grande: index % 11 === 0
                    // A little gap at the bottom, where the cross hangs from.
                    readonly property real angulo: Math.PI * (0.5 + 0.052 + 1.896 * index / (terco.contas - 1))
                    readonly property real onda: {
                        const d = (terco.volta - index / terco.contas + 1) % 1;
                        return Math.max(0, 1 - d * 2.6);
                    }
                    readonly property bool acesa: index < terco.acesas
                    readonly property real brilho: root.entrando ? 0.25 + 0.75 * onda : acesa ? 1 : 0
                    width: (grande ? 8.4 : 5.2) * root.u * (1 + 0.22 * brilho)
                    height: width
                    radius: width / 2
                    x: terco.raio * (1 + Math.cos(angulo)) - width / 2
                    y: terco.raio * (1 + Math.sin(angulo)) - height / 2
                    color: root.erro ? Cores.rubi : grande ? Cores.ouro : Cores.celeste
                    opacity: (grande ? 0.42 : 0.24) + (grande ? 0.58 : 0.76) * brilho
                    Behavior on color { ColorAnimation { duration: 260 } }
                    Behavior on opacity { enabled: !root.entrando; NumberAnimation { duration: 260; easing.type: Easing.OutQuad } }

                    // The glow around a lit bead.
                    Image {
                        anchors.centerIn: parent
                        width: parent.width * 4.6
                        height: width
                        source: "luz.png"
                        opacity: conta.brilho * 0.85
                        visible: opacity > 0.01
                    }
                }
            }

            Item {
                id: cruz
                anchors.horizontalCenter: parent.horizontalCenter
                y: terco.raio * 2 - 7 * root.u
                opacity: 0.9
                Rectangle { x: -1 * root.u; width: 2 * root.u; height: 25 * root.u; radius: width / 2; color: Cores.ouro }
                Rectangle { x: -7.5 * root.u; y: 7 * root.u; width: 15 * root.u; height: 2 * root.u; radius: height / 2; color: Cores.ouro }
            }

            Item {
                id: retrato
                anchors.centerIn: parent
                width: 2 * (terco.raio - 20 * root.u)
                height: width

                Rectangle {
                    anchors.fill: parent
                    radius: width / 2
                    color: Cores.marinho
                    opacity: 0.92
                }
                Serifa {
                    anchors.centerIn: parent
                    visible: foto.status !== Image.Ready
                    font.pixelSize: Math.round(92 * root.u)
                    font.weight: Font.Light
                    font.italic: false
                    color: Cores.celeste
                    text: (root.digitaNome ? nomeDigitado.text : root.pessoa?.apelido ?? "").charAt(0).toUpperCase() || "✦"
                }
                Image {
                    id: foto
                    anchors.fill: parent
                    source: root.pessoa?.foto ?? ""
                    sourceSize: Qt.size(Math.ceil(width * 2), Math.ceil(height * 2))
                    fillMode: Image.PreserveAspectCrop
                    visible: false
                    layer.enabled: true
                }
                Rectangle {
                    id: disco
                    anchors.fill: parent
                    radius: width / 2
                    visible: false
                    layer.enabled: true
                    layer.smooth: true
                }
                MultiEffect {
                    anchors.fill: parent
                    source: foto
                    visible: foto.status === Image.Ready
                    maskEnabled: true
                    maskSource: disco
                    maskThresholdMin: 0.5
                    maskSpreadAtMin: 1
                }
                Rectangle {
                    anchors.fill: parent
                    radius: width / 2
                    color: "transparent"
                    border.width: Math.max(1, root.u)
                    border.color: Cores.silver
                    opacity: 0.28
                }
            }
        }

        // The name, with arrows if there's more than one person.
        Serifa {
            id: nome
            visible: !root.digitaNome
            anchors.horizontalCenter: parent.horizontalCenter
            y: 260 * root.u
            font.italic: false
            font.weight: Font.Medium
            font.letterSpacing: 1.1 * root.u
            width: Math.min(implicitWidth, parent.width - 90 * root.u)
            elide: Text.ElideRight
            font.pixelSize: Math.round(25 * root.u)
            // All lowercase, and not small caps: on a scaled screen Qt draws those wrong, with the
            // capital smaller than the rest.
            text: (root.pessoa?.apelido ?? "").toLowerCase()
        }
        TextInput {
            id: nomeDigitado
            visible: root.digitaNome
            anchors.horizontalCenter: parent.horizontalCenter
            y: 262 * root.u
            width: 300 * root.u
            horizontalAlignment: TextInput.AlignHCenter
            clip: true
            color: Cores.silver
            selectionColor: Cores.imperial
            font { family: "Cormorant Garamond"; weight: Font.Medium; pixelSize: Math.round(23 * root.u) }
            KeyNavigation.tab: senha
            onAccepted: senha.forceActiveFocus()
            Keys.onEscapePressed: root.fechar()
            Serifa {
                anchors.centerIn: parent
                visible: nomeDigitado.text === ""
                opacity: 0.5
                font.pixelSize: Math.round(23 * root.u)
                text: root.dizer.nome
            }
        }
        Repeater {
            model: root.vagas > 1 ? [-1, 1] : []
            Letra {
                required property int modelData
                x: parent.width / 2 + modelData * 205 * root.u - width / 2
                y: 256 * root.u
                font.pixelSize: Math.round(30 * root.u)
                font.weight: Font.Light
                opacity: seta.containsMouse ? 1 : 0.5
                text: modelData < 0 ? "‹" : "›"
                MouseArea { id: seta; anchors.fill: parent; anchors.margins: -12 * root.u; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.trocarPessoa(parent.modelData) }
            }
        }

        // The password: a plain frame whose edge lights up, with a blinking cursor from the start,
        // so it's clear that you can just type.
        Item {
            id: campo
            readonly property bool pronto: senha.activeFocus && !root.entrando
            anchors.horizontalCenter: parent.horizontalCenter
            y: 320 * root.u
            width: 300 * root.u
            height: 46 * root.u

            Rectangle {
                anchors.fill: parent
                color: Qt.alpha(Cores.void_, campo.pronto ? 0.55 : 0.35)
                border.width: Math.max(1, Math.round(root.u))
                border.color: Qt.alpha(root.erro ? Cores.rubi : Cores.silver,
                                       root.erro ? 0.9 : campo.pronto ? 0.55 : areaDaSenha.containsMouse ? 0.35 : 0.18)
                Behavior on color { ColorAnimation { duration: 220 } }
                Behavior on border.color { ColorAnimation { duration: 220 } }
            }
            // The whole glass takes the click, not only the line of text.
            MouseArea {
                id: areaDaSenha
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.IBeamCursor
                onClicked: {
                    senha.forceActiveFocus();
                    descanso.restart();
                }
            }
            // One clock for both cursors: the one beside the hint and the one after the dots.
            Timer {
                id: piscada
                property bool aceso: true
                interval: 550
                repeat: true
                running: campo.pronto && root.aberta
                onRunningChanged: aceso = true
                onTriggered: aceso = !aceso
            }

            TextInput {
                id: senha
                anchors.fill: parent
                anchors.rightMargin: 34 * root.u
                anchors.leftMargin: 34 * root.u
                horizontalAlignment: TextInput.AlignHCenter
                verticalAlignment: TextInput.AlignVCenter
                clip: true
                enabled: root.principal
                readOnly: root.entrando
                echoMode: TextInput.Password
                passwordCharacter: "•"
                passwordMaskDelay: 0
                inputMethodHints: Qt.ImhHiddenText | Qt.ImhSensitiveData | Qt.ImhNoPredictiveText
                color: Cores.silver
                selectionColor: Cores.imperial
                font { family: "Inter Display"; pixelSize: Math.round(20 * root.u); letterSpacing: 4 * root.u }
                cursorDelegate: Rectangle {
                    width: Math.max(1, root.u)
                    color: Cores.celeste
                    visible: campo.pronto && piscada.aceso && senha.text !== ""
                }
                onTextEdited: {
                    piscada.aceso = true;
                    piscada.restart();
                    root.erro = false;
                    root.aviso = "";
                    descanso.restart();
                }
                onAccepted: root.entrar()
                Keys.onPressed: event => {
                    if (event.key === Qt.Key_Escape) {
                        root.fechar();
                    } else if (root.aberta && root.vagas > 1 && senha.text === "" && (event.key === Qt.Key_Up || event.key === Qt.Key_Down)) {
                        root.trocarPessoa(event.key === Qt.Key_Up ? -1 : 1);
                    } else {
                        return;
                    }
                    event.accepted = true;
                }
            }
            Serifa {
                id: dica
                anchors.centerIn: parent
                visible: senha.text === ""
                opacity: campo.pronto ? 0.5 : 0.7
                font.pixelSize: Math.round(18 * root.u)
                text: root.entrando ? "" : root.dizer.senha
            }
            Rectangle {
                anchors.right: dica.left
                anchors.rightMargin: 4 * root.u
                anchors.verticalCenter: parent.verticalCenter
                width: Math.max(1, 1.5 * root.u)
                height: 21 * root.u
                color: Cores.celeste
                visible: campo.pronto && piscada.aceso && senha.text === ""
            }
            Letra {
                anchors.right: parent.right
                anchors.rightMargin: 17 * root.u
                anchors.verticalCenter: parent.verticalCenter
                opacity: senha.text === "" || root.entrando ? 0 : ir.containsMouse ? 1 : 0.65
                Behavior on opacity { NumberAnimation { duration: 200 } }
                font.pixelSize: Math.round(20 * root.u)
                color: Cores.celeste
                text: "→"
                MouseArea { id: ir; anchors.fill: parent; anchors.margins: -10 * root.u; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.entrar() }
            }
        }

        // Wrong password, caps lock, or whatever the system has to say.
        Letra {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 388 * root.u
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.Wrap
            font.pixelSize: Math.round(14 * root.u)
            color: root.erro ? Cores.rubi : Cores.aviso
            text: root.aviso !== "" ? root.aviso : keyboard.capsLock ? root.dizer.maiusculas : ""
        }
    }

    // ---------------------------------------------------------------- the footer
    Item {
        visible: root.principal
        enabled: root.aberta
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 44 * root.u }
        height: 40 * root.u
        z: 2

        // At rest and with the form up, the verse of the hour stays.
        Column {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            spacing: 4 * root.u
            opacity: root.acesa ? 1 : 0
            Behavior on opacity { SequentialAnimation { PauseAnimation { duration: 1400 } NumberAnimation { duration: 1400 } } }
            Serifa {
                anchors.horizontalCenter: parent.horizontalCenter
                font.pixelSize: Math.round(25 * root.u)
                color: Cores.ouro
                opacity: 0.92
                text: Textos.HORAS[root.horaAtual].verso
            }
        }

        // The session: a name that opens a list.
        Letra {
            id: sessoes
            property bool aberto: false
            readonly property string atual: nomes.count > root.sessao ? nomes.itemAt(root.sessao)?.titulo ?? "" : ""
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            font.pixelSize: Math.round(14 * root.u)
            opacity: root.aberta ? (toqueSessao.containsMouse || aberto ? 1 : 0.6) : 0
            Behavior on opacity { NumberAnimation { duration: 350 } }
            text: atual
            MouseArea { id: toqueSessao; anchors.fill: parent; anchors.margins: -10 * root.u; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { sessoes.aberto = !sessoes.aberto; descanso.restart(); } }

            Rectangle {
                x: -16 * root.u
                y: -height - 14 * root.u + 8 * root.u * (1 - opacity)
                width: lista.width + 12 * root.u
                height: lista.height + 12 * root.u
                radius: 10 * root.u
                color: Cores.obsidian
                border.width: Math.max(1, root.u)
                border.color: Cores.noite
                opacity: sessoes.aberto ? 0.97 : 0
                visible: opacity > 0
                Behavior on opacity { NumberAnimation { duration: 180 } }
                Column {
                    id: lista
                    x: 6 * root.u
                    y: 6 * root.u
                    Repeater {
                        id: nomes
                        model: sessionModel
                        Rectangle {
                            id: linha
                            required property int index
                            required property var model
                            readonly property string titulo: model.name ?? ""
                            width: 250 * root.u
                            height: 36 * root.u
                            radius: 6 * root.u
                            color: toque.containsMouse ? Cores.noite : "transparent"
                            Letra {
                                x: 12 * root.u
                                width: parent.width - 24 * root.u
                                elide: Text.ElideRight
                                anchors.verticalCenter: parent.verticalCenter
                                font.pixelSize: Math.round(14 * root.u)
                                color: linha.index === root.sessao ? Cores.celeste : Cores.silver
                                text: linha.titulo
                            }
                            MouseArea { id: toque; anchors.fill: parent; hoverEnabled: true; onClicked: { root.sessao = linha.index; sessoes.aberto = false; root.abrir(); } }
                        }
                    }
                }
            }
        }

        // Sleep, restart, shut down. The name only shows up with the mouse on top.
        Row {
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            spacing: 22 * root.u
            opacity: root.aberta ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 350 } }

            Letra {
                id: teclado
                readonly property var atual: keyboard.layouts?.[keyboard.currentLayout]
                visible: (keyboard.layouts?.length ?? 0) > 1
                anchors.verticalCenter: parent.verticalCenter
                font.pixelSize: Math.round(14 * root.u)
                opacity: tecla.containsMouse ? 1 : 0.6
                text: (atual?.shortName ?? "").toUpperCase()
                MouseArea { id: tecla; anchors.fill: parent; anchors.margins: -10 * root.u; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: keyboard.currentLayout = (keyboard.currentLayout + 1) % keyboard.layouts.length }
            }
            Letra {
                id: rotulo
                property string dica: ""
                anchors.verticalCenter: parent.verticalCenter
                font.pixelSize: Math.round(13 * root.u)
                opacity: dica !== "" ? 0.8 : 0
                Behavior on opacity { NumberAnimation { duration: 180 } }
                onDicaChanged: if (dica !== "") text = dica
            }
            Repeater {
                model: [
                    { icone: "dormir", dica: root.dizer.dormir, pode: sddm.canSuspend, fazer: () => sddm.suspend() },
                    { icone: "reiniciar", dica: root.dizer.reiniciar, pode: sddm.canReboot, fazer: () => sddm.reboot() },
                    { icone: "desligar", dica: root.dizer.desligar, pode: sddm.canPowerOff, fazer: () => sddm.powerOff() }
                ]
                Image {
                    id: botao
                    required property var modelData
                    visible: modelData.pode
                    width: 20 * root.u
                    height: width
                    sourceSize: Qt.size(Math.ceil(width * 2), Math.ceil(width * 2))
                    source: modelData.icone + ".svg"
                    opacity: toqueBotao.containsMouse ? 1 : 0.6
                    Behavior on opacity { NumberAnimation { duration: 180 } }
                    Accessible.role: Accessible.Button
                    Accessible.name: modelData.dica
                    MouseArea {
                        id: toqueBotao
                        anchors.fill: parent
                        anchors.margins: -9 * root.u
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onEntered: rotulo.dica = botao.modelData.dica
                        onExited: if (rotulo.dica === botao.modelData.dica) rotulo.dica = ""
                        onClicked: botao.modelData.fazer()
                    }
                }
            }
        }
    }

    // You're in: the light goes out here and comes back on the desktop.
    Rectangle {
        id: cortina
        anchors.fill: parent
        color: Cores.void_
        opacity: 0
        visible: opacity > 0
        z: 9
        Behavior on opacity { NumberAnimation { duration: 450; easing.type: Easing.InQuad } }
    }
}
