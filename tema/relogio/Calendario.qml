// The calendar: time on top, with the mysteries of the day and the ring of the canonical hours,
// and the month below. The days of Our Lady are in gold.
import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes
import org.kde.kirigami as Kirigami
import "cores.js" as Cores
import "data_sem_ano.js" as Data
import "horas_canonicas.js" as Horas
import "dias_do_mes.js" as Mes
import "calendario.js" as Liturgia
import "marianas.js" as Marianas
import "misterios.js" as Misterios
import "pais.js" as Pais
import "textos_do_rosario.js" as Rosario

Item {
    id: root

    property date agora
    property bool aberto: true
    // How many months away from the current one.
    property int passo: 0
    // "pt", "en"... for the mysteries and the feasts. Empty follows the system.
    property string lingua: ""
    readonly property var rosario: Rosario.na(lingua, Qt.locale().name)
    // The feast under the mouse. Without one, today's.
    property string apontada: ""
    readonly property string deHoje: passo === 0 ? festa(agora.getFullYear(), agora.getMonth(), agora.getDate()) : ""

    readonly property var idioma: Qt.locale()
    readonly property date mostrado: new Date(agora.getFullYear(), agora.getMonth() + passo, 1)
    readonly property int celula: 40

    readonly property var latim: ({
        matinas: "Matutinum", laudes: "Laudes", sexta: "Sexta",
        vesperas: "Vesperæ", completas: "Completorium",
    })
    readonly property real minutos: agora.getHours() * 60 + agora.getMinutes()
    readonly property int hora: {
        let i = 0;
        Horas.HORAS.forEach((h, n) => { if (minutos >= h.inicio) i = n; });
        return i;
    }

    implicitWidth: 7 * celula + 32
    implicitHeight: 454

    function festa(ano, mes, d) {
        return Marianas.festa(ano, mes + 1, d, Pais.PAIS, Liturgia.evangelho);
    }

    // Opened again? Back to this month.
    onAbertoChanged: if (aberto) passo = 0

    function mudar(quanto) {
        grade.sentido = quanto;
        passo += quanto;
    }
    Keys.onLeftPressed: mudar(-1)
    Keys.onRightPressed: mudar(1)

    component Texto: Text {
        color: Cores.silver
        font.family: "Inter Display"
        textFormat: Text.PlainText
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        anchors.topMargin: 12
        spacing: 0

        RowLayout {
            Layout.fillWidth: true
            spacing: 12

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0

                Texto {
                    text: root.agora.toLocaleTimeString(root.idioma, Locale.ShortFormat)
                    font.pixelSize: 40
                    font.weight: Font.ExtraLight
                    font.letterSpacing: -0.5
                }
                Texto {
                    text: root.agora.toLocaleDateString(
                        root.idioma, Data.semAno(root.idioma.dateFormat(Locale.LongFormat)))
                    font.pixelSize: 14
                    font.weight: Font.Light
                    opacity: 0.75
                }
                Texto {
                    Layout.topMargin: 7
                    text: root.rosario[Misterios.doDia(root.agora)]
                    font.family: "Gratia Serif"
                    font.pixelSize: 15
                    color: Cores.celeste
                    opacity: 0.9
                }
            }

            AnelDasHoras {
                Layout.alignment: Qt.AlignTop
                Layout.topMargin: 4
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.topMargin: 14
            Layout.bottomMargin: 12
            implicitHeight: 1
            opacity: 0.22
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 0.5; color: Cores.silver }
                GradientStop { position: 1; color: "transparent" }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 10
            spacing: 2

            Texto {
                Layout.fillWidth: true
                readonly property string nome:
                    root.idioma.standaloneMonthName(root.mostrado.getMonth(), Locale.LongFormat)
                text: nome.charAt(0).toUpperCase() + nome.slice(1) + " " + root.mostrado.getFullYear()
                font.pixelSize: 15
                font.weight: Font.Medium
            }
            Seta {
                visible: root.passo !== 0
                icone: "go-jump-today-symbolic"
                Accessible.name: "Voltar para hoje"
                onClicked: root.mudar(-root.passo)
            }
            Seta {
                icone: "go-previous-symbolic"
                Accessible.name: "Mês anterior"
                onClicked: root.mudar(-1)
            }
            Seta {
                icone: "go-next-symbolic"
                Accessible.name: "Próximo mês"
                onClicked: root.mudar(1)
            }
        }

        Row {
            Layout.topMargin: 6
            Repeater {
                model: 7
                Texto {
                    required property int index
                    width: root.celula
                    horizontalAlignment: Text.AlignHCenter
                    text: root.idioma.standaloneDayName(
                        (index + root.idioma.firstDayOfWeek) % 7, Locale.ShortFormat)
                    font.pixelSize: 11
                    opacity: 0.62
                }
            }
        }

        Item {
            id: grade
            property int sentido: 1
            Layout.topMargin: 4
            implicitWidth: 7 * root.celula
            implicitHeight: 6 * 38

            Grid {
                id: dias
                columns: 7
                Repeater {
                    model: Mes.grade(root.mostrado.getFullYear(), root.mostrado.getMonth(),
                                     root.idioma.firstDayOfWeek % 7)
                    Dia {}
                }
            }

            // The new month slides in gently from the side you went to.
            ParallelAnimation {
                id: chegada
                NumberAnimation {
                    target: dias; property: "opacity"; from: 0; to: 1
                    duration: 260; easing.type: Easing.OutQuint
                }
                NumberAnimation {
                    target: dias; property: "x"; from: grade.sentido < 0 ? -18 : 18; to: 0
                    duration: 320; easing.type: Easing.OutQuint
                }
            }
            Connections {
                target: root
                function onPassoChanged() {
                    chegada.restart();
                }
            }

            WheelHandler {
                acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
                property real soma: 0
                onWheel: evento => {
                    soma += evento.angleDelta.y;
                    if (Math.abs(soma) >= 120) {
                        root.mudar(soma > 0 ? -1 : 1);
                        soma = 0;
                    }
                }
            }
        }

        Texto {
            Layout.fillWidth: true
            Layout.fillHeight: true
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignBottom
            text: root.rosario[root.apontada || root.deHoje] ?? ""
            font.family: "Gratia Serif"
            font.pixelSize: 15
            elide: Text.ElideRight
            color: Cores.ouro
        }
    }

    component Dia: Item {
        id: dia
        required property var modelData
        readonly property bool hoje: modelData.dia === root.agora.getDate()
            && modelData.mes === root.agora.getMonth()
            && modelData.ano === root.agora.getFullYear()
        readonly property string festa: root.festa(modelData.ano, modelData.mes, modelData.dia)

        width: root.celula
        height: 38

        Rectangle {
            anchors.centerIn: parent
            width: 34
            height: 34
            radius: 17
            visible: parent.hoje
            gradient: Gradient {
                GradientStop { position: 0; color: dia.festa ? Qt.lighter(Cores.ouro, 1.15) : Cores.indicador }
                GradientStop { position: 1; color: dia.festa ? Qt.darker(Cores.ouro, 1.3) : Cores.royal }
            }
        }
        Rectangle {
            anchors.centerIn: parent
            width: 34
            height: 34
            radius: 17
            color: parent.festa ? Cores.ouro : Cores.royal
            opacity: sobre.hovered && !parent.hoje ? 0.3 : 0
            Behavior on opacity { NumberAnimation { duration: 160 } }
        }
        Texto {
            anchors.centerIn: parent
            text: parent.modelData.dia
            color: parent.hoje ? (parent.festa ? Cores.void_ : Cores.icone_branco)
                 : parent.festa ? Cores.ouro : parent.modelData.domingo ? Cores.celeste : Cores.silver
            font.pixelSize: 13
            font.weight: parent.hoje || parent.festa ? Font.DemiBold : Font.Normal
            opacity: parent.modelData.fora ? 0.28 : 1
        }
        // and a little dot, so it isn't only a matter of color
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 30
            width: 3
            height: 3
            radius: 1.5
            color: Cores.ouro
            visible: dia.festa !== "" && !dia.hoje
            opacity: dia.modelData.fora ? 0.28 : 1
        }
        HoverHandler {
            id: sobre
            onHoveredChanged: {
                if (hovered) {
                    root.apontada = dia.festa;
                } else if (root.apontada === dia.festa) {
                    root.apontada = "";
                }
            }
        }
    }

    component Seta: MouseArea {
        id: seta
        property string icone
        implicitWidth: 30
        implicitHeight: 30
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Keys.onSpacePressed: clicked(null)
        Keys.onReturnPressed: clicked(null)

        Rectangle {
            anchors.fill: parent
            radius: 15
            color: Cores.royal
            opacity: seta.pressed ? 0.6 : seta.containsMouse || seta.activeFocus ? 0.35 : 0
            Behavior on opacity { NumberAnimation { duration: 160 } }
        }
        Kirigami.Icon {
            roundToIconSize: false
            anchors.centerIn: parent
            width: 16
            height: 16
            source: seta.icone
            isMask: true
            color: Cores.silver
        }
    }

    component Arco: ShapePath {
        property real de
        property real ate
        fillColor: "transparent"
        capStyle: ShapePath.RoundCap
        PathAngleArc {
            centerX: 28
            centerY: 28
            radiusX: 24
            radiusY: 24
            startAngle: de - 90
            sweepAngle: ate - de
        }
    }

    // The whole day on a ring, midnight at the top: a tick at each canonical hour and, lit up,
    // the stretch of the hour we're in.
    component AnelDasHoras: Column {
        spacing: 5

        Item {
            id: anel
            readonly property real inicio: Horas.HORAS[root.hora].inicio / 4
            readonly property real fim:
                (root.hora + 1 < Horas.HORAS.length ? Horas.HORAS[root.hora + 1].inicio : 1440) / 4
            anchors.horizontalCenter: parent.horizontalCenter
            width: 56
            height: 56

            Shape {
                anchors.fill: parent
                preferredRendererType: Shape.CurveRenderer
                Arco { de: 0; ate: 360; strokeColor: Cores.imperial; strokeWidth: 1.5 }
                Arco {
                    de: anel.inicio + 5; ate: anel.fim - 5
                    strokeColor: Cores.indicador; strokeWidth: 2.5
                }
            }
            Repeater {
                model: Horas.HORAS
                Item {
                    required property var modelData
                    anchors.fill: parent
                    rotation: modelData.inicio / 4
                    Rectangle {
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 0
                        width: 1.5
                        height: 7
                        radius: 1
                        color: Cores.silver
                        opacity: 0.7
                    }
                }
            }
            // The little dot for right now.
            Item {
                anchors.fill: parent
                rotation: root.minutos / 4
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 0.5
                    width: 7
                    height: 7
                    radius: 3.5
                    color: Cores.silver
                }
            }
        }
        Texto {
            anchors.horizontalCenter: parent.horizontalCenter
            text: root.latim[Horas.HORAS[root.hora].nome]
            font.family: "Gratia Serif"
            font.pixelSize: 13
            opacity: 0.85
        }
    }
}
