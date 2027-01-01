.pragma library
// Which canonical hour it is, and how far we are into it. Used by the wallpapers and the
// calendar. Uses nothing from Qt and has no clock of its own: the caller passes the minutes.
// It's "var" and not "const" because QML only sees from outside what's declared that way.

// The five hours, in order, with their start in minutes since midnight.
var HORAS = [
    { nome: "matinas", inicio: 0 },
    { nome: "laudes", inicio: 330 },
    { nome: "sexta", inicio: 660 },
    { nome: "vesperas", inicio: 1050 },
    { nome: "completas", inicio: 1260 }
];
var DURACAO = 20; // minutes of transition, from the start of the hour
var MINUTOS_DO_DIA = 1440;

// minutos: since midnight. May have a fraction and go past the day either way.
// Returns {de, para, mistura}:
//   de, para  names of the hours; the same outside a transition
//   mistura   from "de" (0) to "para" (1), linear; 1 outside a transition
function estado(minutos) {
    const agora = ((minutos % MINUTOS_DO_DIA) + MINUTOS_DO_DIA) % MINUTOS_DO_DIA;
    let i = HORAS.length - 1;
    while (HORAS[i].inicio > agora) {
        i--;
    }
    const passados = agora - HORAS[i].inicio;
    if (passados >= DURACAO) {
        return { de: HORAS[i].nome, para: HORAS[i].nome, mistura: 1 };
    }
    const anterior = HORAS[(i + HORAS.length - 1) % HORAS.length];
    return { de: anterior.nome, para: HORAS[i].nome, mistura: passados / DURACAO };
}
