.pragma library
// What the login screen says: Portuguese or English, whichever the system speaks. The prayers
// stay in Latin everywhere.

var PT = {
    senha: "senha", nome: "usuário", errada: "Senha incorreta. Tente de novo.",
    maiusculas: "Caps Lock ligado", dormir: "Suspender", reiniciar: "Reiniciar", desligar: "Desligar"
};
var EN = {
    senha: "password", nome: "username", errada: "Wrong password. Try again.",
    maiusculas: "Caps Lock is on", dormir: "Sleep", reiniciar: "Restart", desligar: "Shut down"
};

// idioma: as in Qt.locale().name, "pt_BR"
function em(idioma) {
    return idioma.startsWith("pt") ? PT : EN;
}

// The names are the ones horas_canonicas.js gives.
var HORAS = {
    matinas: { verso: "Domine, labia mea aperies" },
    laudes: { verso: "Deus, in adiutorium meum intende" },
    sexta: { verso: "Angelus Domini nuntiavit Mariae" },
    vesperas: { verso: "Magnificat anima mea Dominum" },
    completas: { verso: "Salve Regina, Mater misericordiae" }
};
