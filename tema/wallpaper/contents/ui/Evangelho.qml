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

    // "Matthew 5:1-12" in English, "Mt 5,1-12" everywhere else
    readonly property var siglas: ({
        pt: { Mk: "Mc", Lk: "Lc", Jn: "Jo" }, es: { Mk: "Mc", Lk: "Lc" }, fr: { Mk: "Mc", Lk: "Lc" },
        de: { Jn: "Joh" }, la: { Mk: "Mc", Lk: "Lc", Jn: "Io" }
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
        referencia = lingua === "en" ? Leituras.LIVROS[livro] + " " + trecho
            : (siglas[lingua][livro] ?? livro) + " " + trecho.replace(/,/g, ".").replace(/:/g, ",");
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
        font.family: gotica.status === FontLoader.Ready ? gotica.name : "Cormorant Garamond"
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
