import QtQuick
import "calendario.js" as Calendario
import "cores.js" as Cores
import "leituras.js" as Leituras
import "versiculos.js" as Versiculos

// The Gospel of the day, in the corner: one verse of it and where to find it. Everything comes
// from the theme's own files, so there's no network involved. Dolorosa.qml opens this through a
// Loader: if something breaks here, the photo doesn't even notice.
Item {
    id: root

    // "2027-12-25" holds the day still. Only for tests and previews.
    property string diaFixo: ""
    // "pt", "en"... for a verse in another language than the system's. Empty follows the system.
    property string linguaEscolhida: ""
    property real escala: 1
    property string dia: ""
    property string versiculo: ""
    property string referencia: ""

    readonly property string lingua: {
        const l = linguaEscolhida || Qt.locale().name.slice(0, 2);
        return l in Versiculos.TEXTOS ? l : "la"; // the Church's own, for everyone else
    }

    // "St. Matthew 5:1-12" in English, "São Mateus 5,1-12" and so on everywhere else
    readonly property var evangelistas: ({
        pt: { Mt: "São Mateus", Mk: "São Marcos", Lk: "São Lucas", Jn: "São João" },
        en: { Mt: "St. Matthew", Mk: "St. Mark", Lk: "St. Luke", Jn: "St. John" },
        es: { Mt: "San Mateo", Mk: "San Marcos", Lk: "San Lucas", Jn: "San Juan" },
        fr: { Mt: "Saint Matthieu", Mk: "Saint Marc", Lk: "Saint Luc", Jn: "Saint Jean" },
        de: { Mt: "St. Matthäus", Mk: "St. Markus", Lk: "St. Lukas", Jn: "St. Johannes" },
        la: { Mt: "Sanctus Matthæus", Mk: "Sanctus Marcus", Lk: "Sanctus Lucas", Jn: "Sanctus Joannes" },
        ru: { Mt: "Святой Матфей", Mk: "Святой Марк", Lk: "Святой Лука", Jn: "Святой Иоанн" }
    })

    function conferir() {
        const agora = diaFixo !== "" ? new Date(diaFixo + "T12:00:00") : new Date();
        const hoje = [agora.getFullYear(), agora.getMonth() + 1, agora.getDate()];
        if (dia === hoje.join("-")) {
            return;
        }
        const e = Calendario.evangelho(...hoje, Leituras.PAIS);
        const [livro, trecho, verso] = Leituras.LEITURAS[e.chave][e.posicao];
        dia = hoje.join("-");
        versiculo = Versiculos.TEXTOS[lingua][livro + " " + verso];
        referencia = evangelistas[lingua][livro] + " "
            + (lingua === "en" || lingua === "ru" ? trecho : trecho.replace(/,/g, ".").replace(/:/g, ","));
    }

    implicitWidth: 560 * escala
    implicitHeight: texto.height + onde.height + 12 * escala

    Component.onCompleted: conferir()
    onDiaFixoChanged: conferir()
    onLinguaChanged: {
        dia = ""; // same day, but it has to be read again
        conferir();
    }

    Timer {
        interval: 30000
        running: root.diaFixo === ""
        repeat: true
        onTriggered: root.conferir()
    }

    FontLoader {
        id: gotica
        source: Qt.resolvedUrl("../fonts/ManufacturingConsent.ttf")
    }
    component Letra: Text {
        color: Cores.ouro
        textFormat: Text.PlainText
        // The blackletter has no Cyrillic, and Cormorant does.
        font.family: gotica.status === FontLoader.Ready && root.lingua !== "ru" ? gotica.name : "Cormorant Garamond"
        font.weight: root.lingua === "ru" ? Font.DemiBold : Font.Normal
    }

    Letra {
        id: texto
        anchors.bottom: onde.top
        anchors.bottomMargin: 11 * root.escala
        width: root.width
        wrapMode: Text.Wrap
        font.pixelSize: Math.round(25 * root.escala)
        lineHeight: 1.22
        opacity: 0.62
        text: root.versiculo
    }
    // Where it is in the Bible: small, in the clock's font, so the blackletter speaks alone.
    Letra {
        id: onde
        anchors.bottom: parent.bottom
        font.family: "Inter Display"
        font.pixelSize: Math.round(13 * root.escala)
        font.letterSpacing: 0.5 * root.escala
        opacity: 0.6
        text: root.referencia
    }

    opacity: 0
    NumberAnimation on opacity {
        running: gotica.status !== FontLoader.Loading
        to: 1
        duration: 1600
        easing.type: Easing.InOutQuad
    }
}
