// The light behind the apps on the panel, coming and going slowly. Plasma changes the drawing of
// a button all at once, so here each button gets a drawing with no light and no line, and this
// theme's own behind it, which can fade. Plasma still does everything else.
// Like the Mensageiro, this goes into a widget that isn't ours: the clock opens it through a
// Loader, and if a new version changes something, the usual drawing stays and nobody notices.
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.ksvg as KSvg
import "cores.js" as Cores

Item {
    id: root

    readonly property string comLuz: "widgets/tasks"
    readonly property string semLuz: "widgets/gratiaplena-tarefas"
    property Item lista: null
    readonly property bool pronto: lista !== null

    // Looks for the list of apps, starting from the panel's window.
    function procurar(item) {
        if (item?.taskList?.stripeCount !== undefined) {
            return item.taskList;
        }
        for (const filho of item?.children ?? []) {
            const achada = procurar(filho);
            if (achada) {
                return achada;
            }
        }
        return null;
    }
    function vestir() {
        for (const botao of lista?.children ?? []) {
            const quadro = Array.from(botao.children).find(f => f.basePrefix !== undefined);
            if (quadro && quadro.imagePath === comLuz) {
                luz.createObject(quadro, { quadro: quadro, botao: botao });
            }
        }
    }

    Component.onCompleted: {
        lista = procurar(Window.window?.contentItem);
        vestir();
    }
    Connections {
        target: root.lista
        function onChildrenChanged() {
            Qt.callLater(root.vestir);
        }
    }

    Component {
        id: luz

        Item {
            id: atras

            required property Item quadro
            required property Item botao
            readonly property string estado: quadro.basePrefix
            readonly property bool comMouse: quadro.isHovered === true
            // false until it's in place, so even the first light comes up slowly
            property bool acordada: false

            anchors.fill: parent
            z: -1

            KSvg.FrameSvgItem {
                readonly property real forca: !atras.acordada ? 0
                    : atras.estado === "focus" ? (atras.comMouse ? 1 : .8)
                    : atras.comMouse && atras.estado !== "attention" ? .55 : 0

                anchors.fill: parent
                imagePath: "widgets/tabbar"
                prefix: "south-active-tab"
                opacity: forca
                visible: opacity > 0
                Behavior on opacity {
                    id: mudanca
                    // lights up sooner than it goes out, like a lamp
                    NumberAnimation {
                        duration: Kirigami.Units.longDuration * (mudanca.targetValue > 0 ? 1.75 : 2.75)
                        easing.type: Easing.InOutSine
                    }
                }
            }
            Rectangle {
                readonly property real parte: !atras.acordada ? 0
                    : ({ focus: .36, normal: .15, minimized: .1 })[atras.estado] ?? 0

                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 1
                width: Math.round(parent.width * parte)
                height: 2
                radius: 1
                color: atras.estado === "focus" ? Cores.indicador : Cores.prata_apagada
                opacity: parte > 0 ? 1 : 0
                Behavior on width {
                    NumberAnimation {
                        duration: Kirigami.Units.longDuration * 1.5
                        easing.type: Easing.InOutCubic
                    }
                }
                Behavior on color {
                    ColorAnimation { duration: Kirigami.Units.longDuration * 1.5 }
                }
                Behavior on opacity {
                    NumberAnimation { duration: Kirigami.Units.longDuration * 1.5 }
                }
            }

            Component.onCompleted: {
                quadro.imagePath = root.semLuz;
                acordada = true;
            }
            Connections {
                target: root
                function onIndoEmbora() {
                    atras.quadro.imagePath = root.comLuz;
                    atras.destroy();
                }
            }
        }
    }

    // Whoever takes the clock off the panel gets Plasma's drawing back.
    signal indoEmbora()
    Component.onDestruction: indoEmbora()
}
