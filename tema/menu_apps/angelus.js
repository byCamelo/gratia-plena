.pragma library
// The bells ring the Angelus at six, at noon and at six again.
var HORAS = [6, 12, 18];
var MINUTOS = 5; // how long the stars stay lit

function tocando(quando) {
    return HORAS.includes(quando.getHours()) && quando.getMinutes() < MINUTOS;
}
