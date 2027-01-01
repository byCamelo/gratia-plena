.pragma library
// Which Gospel the Church reads on a given day: year, month and day in, the key of
// evangelhos.txt out. All of it is arithmetic around Easter and Advent, so it needs no network
// and never runs out. Uses nothing from Qt.

var DIA = 86400000;

function dia(ano, mes, d) { return Date.UTC(ano, mes - 1, d) / DIA; }
function semana(n) { return (n + 4) % 7; } // 0 is Sunday; day zero, 1970-01-01, was a Thursday
function domingoDesde(n) { return n + (7 - semana(n)) % 7; }

// Easter, by the anonymous Gregorian algorithm.
function pascoa(ano) {
    const a = ano % 19, b = Math.floor(ano / 100), c = ano % 100;
    const d = (19 * a + b - Math.floor(b / 4) - Math.floor((b - Math.floor((b + 8) / 25) + 1) / 3) + 15) % 30;
    const e = (32 + 2 * (b % 4) + 2 * Math.floor(c / 4) - d - c % 4) % 7;
    const m = Math.floor((a + 11 * d + 22 * e) / 451);
    const t = d + e - 7 * m + 114;
    return dia(ano, Math.floor(t / 31), t % 31 + 1);
}

// The first Sunday of Advent: the fourth before Christmas.
function advento(ano) { return domingoDesde(dia(ano, 11, 27)); }

// A few countries keep these on their own weekday; the others move them to Sunday.
var EPIFANIA_DIA_6 = ["IT", "ES", "DE", "AT", "PL", "HR", "SK", "VA", "GR", "SE", "FI"];
var ASCENSAO_QUINTA = ["FR", "DE", "AT", "CH", "BE", "LU", "NL", "VA", "GB", "SE", "NO", "DK", "FI"];
var CORPUS_QUINTA = ["BR", "PT", "DE", "AT", "CH", "PL", "HR", "VA", "ES"];

var MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
// These win over a Sunday of ordinary time. The other feasts give way to it.
var FORTES = ["fev2", "jun24", "jun29", "ago6", "ago15", "set14", "nov1", "nov2", "nov9"];
var FESTAS = ["jan25", "fev2", "fev22", "mar19", "mar25", "abr25", "mai3", "mai14", "mai31", "jun24",
    "jun29", "jul3", "jul22", "jul25", "jul29", "ago6", "ago10", "ago15", "ago24", "ago29", "set8",
    "set14", "set15", "set21", "set29", "out2", "out18", "out28", "nov1", "nov2", "nov9", "nov30", "dez8"];

// pais: two letters, like "BR". Returns {chave, posicao}: posicao is the place in the line, for
// the keys that have several readings.
function evangelho(ano, mes, d, pais) {
    const hoje = dia(ano, mes, d), dow = semana(hoje);
    const doAdvento = advento(ano), novo = hoje >= doAdvento;
    const ciclo = "CAB"[(novo ? ano + 1 : ano) % 3]; // 2026 is A, 2027 is B
    const so = chave => ({ chave: chave, posicao: 0 });
    const ou = (chave, i) => ({ chave: chave, posicao: i });
    const br = pais === "BR";

    // ---- Christmas time, on both sides of the new year
    if (mes === 12 && d >= 25) {
        const familia = semana(dia(ano, 12, 25)) === 0 ? dia(ano, 12, 30) : domingoDesde(dia(ano, 12, 26));
        return hoje === familia ? so("familia" + ciclo) : so("dez" + d);
    }
    const epifania = EPIFANIA_DIA_6.includes(pais) ? dia(ano, 1, 6) : domingoDesde(dia(ano, 1, 2));
    // With Epiphany on the 7th or 8th, the Baptism comes the very next day.
    const batismo = epifania > dia(ano, 1, 6) ? epifania + 1 : domingoDesde(epifania + 1);
    if (hoje <= batismo) {
        if (d === 1) return so("jan1");
        if (hoje === epifania) return so("epifania");
        if (hoje === batismo) return so("batismo" + ciclo);
        if (hoje < epifania) return dow === 0 ? so("natal2") : so("jan" + d);
        return ou("epi", dow - 1);
    }

    const ressurreicao = pascoa(ano), cinzas = ressurreicao - 46, pentecostes = ressurreicao + 49;
    const ascensao = ressurreicao + (ASCENSAO_QUINTA.includes(pais) ? 39 : 42);
    const corpus = ressurreicao + (CORPUS_QUINTA.includes(pais) ? 60 : 63);
    const rei = doAdvento - 7, coracao = ressurreicao + 68;

    // ---- the days nothing can move
    if (hoje === cinzas) return so("cinzas");
    if (hoje >= ressurreicao - 7 && hoje < ressurreicao + 7) {
        if (hoje === ressurreicao - 7) return so("ramos" + ciclo);
        if (hoje === ressurreicao - 1) return so("vigilia" + ciclo);
        if (hoje < ressurreicao) return ou("santa", dow - 1);
        return hoje === ressurreicao ? so("pascoa") : ou("pas1", dow - 1);
    }
    if (hoje === ascensao) return so("ascensao" + ciclo);
    if (hoje === pentecostes) return so("pentecostes");
    if (hoje === pentecostes + 7) return so("trindade" + ciclo);
    if (hoje === corpus) return so("corpus" + ciclo);
    if (hoje === coracao) return so("coracao" + ciclo);
    if (hoje === rei) return so("rei" + ciclo);

    // ---- feasts
    const festa = _festa(ano, hoje, dow, br, ressurreicao, cinzas, pentecostes, doAdvento);
    if (festa) return so(festa === "ago6" ? festa + ciclo : festa);
    if (hoje === pentecostes + 1) return so("maeDaIgreja");
    // It gives way when a saint with an obligatory memorial falls on the same day.
    if (hoje === coracao + 1 && !(mes === 6 && [1, 3, 5, 11, 13].includes(d))) return so("coracaoDeMaria");

    // ---- the seasons
    if (novo) {
        const n = Math.floor((hoje - doAdvento) / 7) + 1;
        if (dow === 0) return so("adv" + n + ciclo);
        return mes === 12 && d >= 17 ? so("dez" + d) : ou("adv" + n, dow - 1);
    }
    if (hoje > cinzas && hoje < ressurreicao) {
        const n = Math.floor((hoje - cinzas - 4) / 7) + 1;
        if (hoje < cinzas + 4) return so("cinzas" + dow);
        if (dow === 0) return so("qua" + n + ciclo);
        if (n === 5 && dow === 1 && ciclo === "C") return so("qua5Cseg"); // the same as Sunday's
        return ou("qua" + n, dow - 1);
    }
    if (hoje > ressurreicao && hoje < pentecostes) {
        const n = Math.floor((hoje - ressurreicao) / 7) + 1;
        if (dow === 0) return so("pas" + n + ciclo);
        if (n === 4 && dow === 1 && ciclo === "A") return so("pas4Aseg");
        return ou("pas" + n, dow - 1);
    }
    // Ordinary time: counts up from the Baptism, and after Pentecost counts back from Christ the
    // King, which is always the 34th.
    const domingo = hoje - dow;
    const n = hoje < cinzas ? Math.floor((domingo - (batismo - semana(batismo))) / 7) + 1 : 34 - (rei - domingo) / 7;
    // In year A the Sunday before already read Monday's, so the week moves up.
    if (n === 18 && ciclo === "A" && (dow === 1 || dow === 2)) return so(dow === 1 ? "com18Aseg" : "com18Ater");
    return dow === 0 ? ou("com" + ciclo, n - 2) : ou("com" + n, dow - 1);
}

function _festa(ano, hoje, dow, br, ressurreicao, cinzas, pentecostes, doAdvento) {
    const em = nome => dia(ano, MESES.indexOf(nome.slice(0, 3)) + 1, Number(nome.slice(3)));
    // Two solemnities that run away from Sundays, from Holy Week and from the week of Easter.
    const fugir = (n, antes) => {
        if (n >= ressurreicao - 7 && n < ressurreicao + 8) return antes ? ressurreicao - 8 : ressurreicao + 8;
        return semana(n) === 0 && n > cinzas && n < ressurreicao ? n + 1 : n;
    };
    if (br) {
        if (hoje === dia(ano, 10, 12)) return "aparecida";
        if (hoje === dia(ano, 12, 12) && dow !== 0) return "guadalupe";
        if (hoje === dia(ano, 7, 16) && dow !== 0) return "carmo";
    }
    for (const nome of FESTAS) {
        let quando = em(nome);
        if (nome === "mar19") quando = fugir(quando, true);
        else if (nome === "mar25") quando = fugir(quando, false);
        else if (nome === "dez8" && semana(quando) === 0) quando++;
        // Brazil keeps these three on a Sunday.
        else if (br && nome === "jun29") quando = domingoDesde(quando - 1);
        else if (br && (nome === "ago15" || nome === "nov1")) quando = domingoDesde(quando);
        if (hoje !== quando) continue;
        if (dow === 0 && !FORTES.includes(nome)) return "";
        if (dow === 0 && hoje > cinzas && hoje < pentecostes) return "";
        return nome;
    }
    return "";
}
