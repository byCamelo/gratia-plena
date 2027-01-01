// Gold over the twelve stars of the menu icon. At the Angelus they light up one by one, and on
// Our Lady's feasts they stay lit all day. The rest of the time there's nothing here to see.
import QtQuick
import "angelus.js" as Angelus
import "anel.js" as Anel
import "calendario.js" as Liturgia
import "cores.js" as Cores
import "marianas.js" as Marianas
import "pais.js" as Pais

Canvas {
    id: root

    property date agora: new Date()
    readonly property bool festa: Marianas.festa(agora.getFullYear(), agora.getMonth() + 1, agora.getDate(),
                                                 Pais.PAIS, Liturgia.evangelho) !== ""
    readonly property bool angelus: Angelus.tocando(agora)
    // How many are lit. The fraction is the one that's still waking up.
    property real acesas: 0
    property int ritmo: 2000 // ms per star

    function levar(quantas, tempo) {
        caminho.stop();
        caminho.to = quantas;
        caminho.duration = tempo;
        caminho.start();
    }
    function conferir() {
        if (angelus) {
            acesas = 0;
            levar(12, 12 * ritmo);
        } else {
            levar(festa ? 12 : 0, ritmo);
        }
    }

    visible: acesas > 0
    onAngelusChanged: conferir()
    onFestaChanged: if (!angelus) conferir()
    onAcesasChanged: requestPaint()
    Component.onCompleted: conferir()

    NumberAnimation {
        id: caminho
        target: root
        property: "acesas"
    }

    onPaint: {
        const c = getContext("2d");
        c.reset();
        c.scale(width / 96, height / 96);
        for (let i = 0; i < acesas; i++) {
            const giro = i * Math.PI / 6, r = Anel.PONTA, k = Anel.CURVA;
            const x = 48 + Anel.RAIO * Math.sin(giro), y = 48 - Anel.RAIO * Math.cos(giro);
            c.globalAlpha = Math.min(1, acesas - i);
            c.fillStyle = Cores.sel_ouro;
            c.beginPath();
            c.moveTo(x, y - r);
            c.quadraticCurveTo(x + k, y - k, x + r, y);
            c.quadraticCurveTo(x + k, y + k, x, y + r);
            c.quadraticCurveTo(x - k, y + k, x - r, y);
            c.quadraticCurveTo(x - k, y - k, x, y - r);
            c.fill();
        }
    }
}
