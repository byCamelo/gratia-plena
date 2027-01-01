// What the menu looks like: search on top, categories on the left, apps on the right and the
// session at the bottom. The keyboard stays in the search box; the arrows walk the apps.
import QtQuick
import QtQuick.Effects
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import "cores.js" as Cores
import "textos.js" as Textos

FocusScope {
    id: root

    property var aplicativos
    property var busca
    property var sessao
    property string nome
    property url rosto
    property bool aberto: true
    signal fechar

    readonly property var textos: Textos.no(Qt.locale().name)
    readonly property bool buscando: campo.text.trim() !== ""
    readonly property var achados: buscando && busca && busca.count > 0 ? busca.modelForRow(0) : null
    readonly property var favoritos: aplicativos ? aplicativos.favoritesModel : null
    // Where the grid's icons come from: favorites or the chosen category. Reads dados.revisao
    // because each category's model becomes a different one when the system's apps change.
    readonly property var mostrados: categorias.currentIndex <= 0 || dados.revisao < 0
        ? favoritos : aplicativos.modelForRow(categorias.currentIndex - 1)
    // If someone hits Enter before the search answers, the row to open waits here. -1 is none.
    property int pendente: -1
    readonly property bool procurando: busca?.querying ?? false

    implicitWidth: 720
    implicitHeight: 580

    onProcurandoChanged: {
        if (!procurando && pendente >= 0) {
            const linha = pendente;
            pendente = -1;
            if (linha < (achados?.count ?? 0)) {
                abrir(achados, linha);
            }
        }
    }
    onAbertoChanged: {
        pendente = -1;
        if (aberto) {
            campo.text = "";
            categorias.currentIndex = 0;
            grade.currentIndex = 0;
            campo.forceActiveFocus();
        }
    }
    Component.onCompleted: campo.forceActiveFocus()

    function abrir(modelo, linha) {
        if (modelo && linha >= 0 && modelo.trigger(linha, "", null) !== false) {
            root.fechar();
        }
    }

    // The same prayers as the terminal, in circles around the crown. The image is a crop the
    // size of the menu (arte/terminal/desenhar_oracoes.py). Change one, change the other.
    Image {
        anchors.fill: parent
        anchors.margins: -8
        source: Qt.resolvedUrl("../images/oracoes.png")
        fillMode: Image.Pad
        horizontalAlignment: Image.AlignRight
        verticalAlignment: Image.AlignBottom
        asynchronous: true
        opacity: root.buscando ? 0.4 : 0.75
        Behavior on opacity { NumberAnimation { duration: 240 } }
        layer.enabled: true
        layer.effect: MultiEffect {
            maskEnabled: true
            maskSource: canto
            maskThresholdMin: 0.5
            maskSpreadAtMin: 1
        }
    }
    Rectangle {
        id: canto
        anchors.fill: parent
        anchors.margins: -8
        radius: 16
        visible: false
        layer.enabled: true
    }

    component Texto: Text {
        color: Cores.silver
        font.family: "Inter"
        font.pixelSize: 13
        elide: Text.ElideRight
        textFormat: Text.PlainText
    }

    // The highlight that slides from one item to the next.
    component Realce: Rectangle {
        radius: 11
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.alpha(Cores.royal, 0.5) }
            GradientStop { position: 1; color: Qt.alpha(Cores.royal, 0.32) }
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 12
        spacing: 14

        // Search
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 44
            radius: 22
            color: Qt.alpha(Cores.void_, 0.45)
            border.width: 1
            border.color: root.buscando ? Qt.alpha(Cores.indicador, 0.8) : Qt.alpha(Cores.silver, 0.12)
            Behavior on border.color { ColorAnimation { duration: 180 } }

            Kirigami.Icon {
                roundToIconSize: false
                id: lupa
                anchors.left: parent.left
                anchors.leftMargin: 16
                anchors.verticalCenter: parent.verticalCenter
                width: 20
                height: 20
                source: "search-symbolic"
                isMask: true
                color: Cores.silver
                opacity: 0.8
            }
            TextInput {
                id: campo
                anchors.left: lupa.right
                anchors.leftMargin: 10
                anchors.right: parent.right
                anchors.rightMargin: 18
                anchors.verticalCenter: parent.verticalCenter
                focus: true
                clip: true
                color: Cores.silver
                selectionColor: Cores.royal
                selectedTextColor: Cores.icone_branco
                font.family: "Inter"
                font.pixelSize: 14
                Accessible.name: root.textos.buscar
                onTextChanged: {
                    root.pendente = -1;
                    root.busca.query = text.trim();
                    lista.currentIndex = 0;
                }

                Keys.onPressed: tecla => {
                    const alvo = root.buscando ? lista : grade;
                    let feito = true;
                    switch (tecla.key) {
                    case Qt.Key_Down: alvo.descer(); break;
                    case Qt.Key_Up: alvo.subir(); break;
                    case Qt.Key_Left:
                    case Qt.Key_Right:
                        if (root.buscando) {
                            feito = false;
                        } else if (tecla.key === Qt.Key_Left) {
                            grade.moveCurrentIndexLeft();
                        } else {
                            grade.moveCurrentIndexRight();
                        }
                        break;
                    case Qt.Key_Tab:
                        categorias.currentIndex = (categorias.currentIndex + 1) % categorias.count;
                        break;
                    case Qt.Key_Backtab:
                        categorias.currentIndex =
                            (categorias.currentIndex + categorias.count - 1) % categorias.count;
                        break;
                    case Qt.Key_Return:
                    case Qt.Key_Enter:
                        if (root.buscando && root.procurando) {
                            root.pendente = Math.max(0, lista.currentIndex);
                        } else {
                            root.abrir(alvo.model, alvo.currentIndex);
                        }
                        break;
                    case Qt.Key_Escape:
                        if (root.buscando) {
                            campo.text = "";
                        } else {
                            root.fechar();
                        }
                        break;
                    default: feito = false;
                    }
                    tecla.accepted = feito;
                }

                Texto {
                    anchors.fill: parent
                    verticalAlignment: Text.AlignVCenter
                    text: root.textos.buscar
                    font.pixelSize: 14
                    opacity: campo.text === "" ? 0.6 : 0
                    Behavior on opacity { NumberAnimation { duration: 120 } }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            // Categories
            ListView {
                id: categorias
                Layout.preferredWidth: 172
                Layout.fillHeight: true
                clip: true
                spacing: 2
                boundsBehavior: Flickable.StopAtBounds
                opacity: root.buscando ? 0.35 : 1
                Behavior on opacity { NumberAnimation { duration: 180 } }
                highlight: Realce {}
                highlightMoveDuration: 140
                highlightResizeDuration: 0
                // The first row is the favorites; the rest comes from the model.
                model: (root.aplicativos?.count ?? 0) + 1
                onCurrentIndexChanged: {
                    grade.currentIndex = 0;
                    troca.restart();
                }

                delegate: MouseArea {
                    id: categoria
                    required property int index
                    readonly property var linha: index > 0 && dados.revisao >= 0
                        ? dados.objectAt(index - 1) : null
                    width: ListView.view.width
                    height: 36
                    hoverEnabled: true
                    Accessible.role: Accessible.PageTab
                    Accessible.name: rotulo.text
                    onClicked: {
                        campo.text = "";
                        categorias.currentIndex = index;
                    }

                    Rectangle {
                        anchors.fill: parent
                        radius: 11
                        color: Cores.silver
                        opacity: categoria.containsMouse && !categoria.ListView.isCurrentItem ? 0.07 : 0
                        Behavior on opacity { NumberAnimation { duration: 160 } }
                    }
                    Kirigami.Icon {
                        roundToIconSize: false
                        id: figura
                        anchors.left: parent.left
                        anchors.leftMargin: 12
                        anchors.verticalCenter: parent.verticalCenter
                        width: 20
                        height: 20
                        source: categoria.index === 0 ? "bookmarks-symbolic"
                                                      : categoria.linha?.icone ?? ""
                        isMask: true
                        color: Cores.silver
                    }
                    Texto {
                        id: rotulo
                        anchors.left: figura.right
                        anchors.leftMargin: 11
                        anchors.right: parent.right
                        anchors.rightMargin: 8
                        anchors.verticalCenter: parent.verticalCenter
                        text: categoria.index === 0 ? root.textos.favoritos
                                                    : categoria.linha?.texto ?? ""
                        font.weight: categoria.ListView.isCurrentItem ? Font.Medium : Font.Normal
                    }
                }
            }
            Instantiator {
                id: dados
                // objectAt won't tell you when what it returns changes, so someone has to.
                property int revisao: 0
                model: root.aplicativos
                onObjectAdded: revisao++
                onObjectRemoved: revisao++
                delegate: QtObject {
                    required property var model
                    readonly property string texto: model.display ?? ""
                    readonly property var icone: model.decoration
                }
            }

            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true

                // Apps
                GridView {
                    id: grade
                    anchors.fill: parent
                    visible: !root.buscando
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    cellWidth: Math.floor(width / 4)
                    cellHeight: 112
                    model: root.mostrados
                    highlight: Item { Realce { anchors.fill: parent; anchors.margins: 3 } }
                    highlightMoveDuration: 70 // short: it has to keep up with the mouse
                    keyNavigationWraps: false
                    function descer() { moveCurrentIndexDown(); }
                    function subir() { moveCurrentIndexUp(); }

                    ParallelAnimation {
                        id: troca
                        NumberAnimation {
                            target: grade; property: "opacity"; from: 0; to: 1
                            duration: 240; easing.type: Easing.OutQuint
                        }
                        NumberAnimation {
                            target: grade.contentItem; property: "scale"; from: 0.985; to: 1
                            duration: 300; easing.type: Easing.OutQuint
                        }
                    }

                    delegate: MouseArea {
                        id: celula
                        required property int index
                        required property var model
                        readonly property string ident: model.favoriteId ?? ""
                        readonly property bool favorito: ident !== "" && (root.favoritos?.count ?? 0) >= 0
                            && (root.favoritos?.isFavorite(ident) ?? false)

                        width: grade.cellWidth
                        height: grade.cellHeight
                        hoverEnabled: true
                        Accessible.role: Accessible.Button
                        Accessible.name: nomeDoApp.text
                        onEntered: grade.currentIndex = index
                        onClicked: root.abrir(grade.model, index)

                        Kirigami.Icon {
                            roundToIconSize: false
                            id: icone
                            anchors.horizontalCenter: parent.horizontalCenter
                            y: 16
                            width: 48
                            height: 48
                            source: celula.model.decoration
                            scale: celula.pressed ? 0.92 : celula.containsMouse ? 1.06 : 1
                            Behavior on scale { NumberAnimation { duration: 110; easing.type: Easing.OutQuint } }
                        }
                        Texto {
                            id: nomeDoApp
                            anchors.top: icone.bottom
                            anchors.topMargin: 8
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.margins: 10
                            horizontalAlignment: Text.AlignHCenter
                            wrapMode: Text.Wrap
                            maximumLineCount: 2
                            lineHeight: 0.95
                            font.pixelSize: 12
                            text: celula.model.display ?? ""
                        }

                        // The star that adds to favorites.
                        MouseArea {
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.margins: 8
                            width: 24
                            height: 24
                            visible: celula.ident !== ""
                            hoverEnabled: true
                            opacity: containsMouse ? 1 : celula.containsMouse ? 0.55 : 0
                            Behavior on opacity { NumberAnimation { duration: 160 } }
                            Accessible.role: Accessible.CheckBox
                            Accessible.name: root.textos.favoritar
                            Accessible.checked: celula.favorito
                            onEntered: grade.currentIndex = celula.index
                            onClicked: celula.favorito ? root.favoritos.removeFavorite(celula.ident)
                                                       : root.favoritos.addFavorite(celula.ident)

                            Kirigami.Icon {
                                roundToIconSize: false
                                anchors.centerIn: parent
                                width: 16
                                height: 16
                                source: "bookmarks-symbolic"
                                isMask: true
                                color: celula.favorito ? Cores.indicador : Cores.silver
                            }
                        }
                    }
                }

                // Search results
                ListView {
                    id: lista
                    anchors.fill: parent
                    visible: root.buscando
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    model: root.achados
                    highlight: Realce {}
                    highlightMoveDuration: 70
                    highlightResizeDuration: 0
                    function descer() { incrementCurrentIndex(); }
                    function subir() { decrementCurrentIndex(); }

                    delegate: MouseArea {
                        id: achado
                        required property int index
                        required property var model
                        width: ListView.view.width
                        height: 48
                        hoverEnabled: true
                        Accessible.role: Accessible.Button
                        Accessible.name: titulo.text
                        onEntered: lista.currentIndex = index
                        onClicked: root.abrir(lista.model, index)

                        Kirigami.Icon {
                            roundToIconSize: false
                            id: marca
                            anchors.left: parent.left
                            anchors.leftMargin: 10
                            anchors.verticalCenter: parent.verticalCenter
                            width: 32
                            height: 32
                            source: achado.model.decoration
                        }
                        Texto {
                            id: titulo
                            anchors.left: marca.right
                            anchors.leftMargin: 12
                            anchors.right: grupo.left
                            anchors.rightMargin: 12
                            anchors.verticalCenter: parent.verticalCenter
                            text: achado.model.display ?? ""
                            font.pixelSize: 14
                        }
                        Texto {
                            id: grupo
                            anchors.right: parent.right
                            anchors.rightMargin: 14
                            anchors.verticalCenter: parent.verticalCenter
                            text: achado.model.group ?? ""
                            font.pixelSize: 11
                            opacity: 0.5
                        }
                    }
                }
                Texto {
                    anchors.centerIn: parent
                    visible: root.buscando && !(root.busca?.querying ?? false) && lista.count === 0
                    text: root.textos.nada
                    opacity: 0.5
                }
            }
        }

        // Who's logged in, and the session buttons
        RowLayout {
            Layout.fillWidth: true
            spacing: 10

            Item {
                implicitWidth: 34
                implicitHeight: 34

                Image {
                    id: foto
                    anchors.fill: parent
                    source: root.rosto
                    sourceSize: Qt.size(102, 102)
                    mipmap: true
                    fillMode: Image.PreserveAspectCrop
                    visible: false
                }
                Rectangle {
                    id: disco
                    anchors.fill: parent
                    radius: width / 2
                    visible: false
                    layer.enabled: true
                }
                MultiEffect {
                    anchors.fill: parent
                    source: foto
                    maskEnabled: true
                    maskSource: disco
                    maskThresholdMin: 0.5
                    maskSpreadAtMin: 1
                    visible: foto.status === Image.Ready
                }
                Kirigami.Icon {
                    roundToIconSize: false
                    anchors.fill: parent
                    source: "user-identity-symbolic"
                    isMask: true
                    color: Cores.silver
                    visible: foto.status !== Image.Ready
                }
            }
            Texto {
                Layout.fillWidth: true
                text: root.nome
                font.weight: Font.Medium
            }

            Repeater {
                model: root.sessao
                delegate: MouseArea {
                    id: acao
                    required property int index
                    required property var model
                    // Whatever doesn't fit here still shows up in the search.
                    readonly property var simbolos: ({
                        "lock-screen": "system-lock-screen-symbolic", "logout": "system-log-out-symbolic",
                        "suspend": "system-suspend-symbolic", "reboot": "system-reboot-symbolic",
                        "shutdown": "system-shutdown-symbolic",
                    })
                    visible: (model.favoriteId ?? "") in simbolos
                    implicitWidth: 36
                    implicitHeight: 36
                    hoverEnabled: true
                    activeFocusOnTab: true
                    Accessible.role: Accessible.Button
                    Accessible.name: model.display ?? ""
                    onClicked: root.abrir(root.sessao, index)

                    Rectangle {
                        anchors.fill: parent
                        radius: 18
                        color: Cores.royal
                        opacity: acao.pressed ? 0.65 : acao.containsMouse ? 0.4 : 0
                        Behavior on opacity { NumberAnimation { duration: 160 } }
                    }
                    Kirigami.Icon {
                        roundToIconSize: false
                        anchors.centerIn: parent
                        width: 20
                        height: 20
                        source: acao.simbolos[acao.model.favoriteId] ?? ""
                        isMask: true
                        color: Cores.silver
                    }
                    Rectangle {
                        anchors.bottom: parent.top
                        anchors.bottomMargin: 6
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: dica.implicitWidth + 18
                        height: 26
                        radius: 9
                        color: Cores.noite
                        opacity: acao.containsMouse ? 1 : 0
                        Behavior on opacity { NumberAnimation { duration: 160 } }
                        Texto {
                            id: dica
                            anchors.centerIn: parent
                            text: acao.model.display ?? ""
                            font.pixelSize: 11
                        }
                    }
                }
            }
        }
    }
}
