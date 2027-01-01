.pragma library
// The days the Church keeps for Our Lady. The ones that move (because of Lent, of a Sunday, or of
// the country) come from the same calendar as the Gospel of the day, so they always agree.

// What the Gospel's calendar calls them -> the name of the feast in textos_do_rosario.js
var DO_EVANGELHO = {
    jan1: "maeDeDeus", mar25: "anunciacao", mai31: "visitacao", ago15: "assuncao", set8: "natividade",
    set15: "dores", dez8: "imaculada", maeDaIgreja: "maeDaIgreja", coracaoDeMaria: "coracao",
    aparecida: "aparecida", guadalupe: "guadalupe", carmo: "carmo"
};
// Memorials with a fixed date: month-day. They give way to Sundays and to the days of the Lord.
var MEMORIAS = {
    "2-11": "lourdes", "5-13": "fatima", "7-16": "carmo", "8-5": "neves", "8-22": "rainha",
    "9-12": "nome", "10-7": "rosario", "11-21": "apresentacao", "12-10": "loreto", "12-12": "guadalupe"
};
var DO_SENHOR = /^(cinzas|santa|ascensao|corpus|coracao[ABC]|ramos|vigilia|pas1)/;

// "evangelho" is the function of calendario.js. Returns the feast, or "" on any other day.
function festa(ano, mes, d, pais, evangelho) {
    const chave = evangelho(ano, mes, d, pais).chave;
    if (DO_EVANGELHO[chave]) return DO_EVANGELHO[chave];
    const domingo = new Date(ano, mes - 1, d).getDay() === 0;
    return domingo || DO_SENHOR.test(chave) ? "" : MEMORIAS[mes + "-" + d] ?? "";
}
