.pragma library
// The date without the year, based on each language's long format. Uses nothing from Qt.

// padrao: a Qt date format, like "dddd, d 'de' MMMM 'de' yyyy". Returns the same thing minus
// the year and whatever ties it to the rest: "dddd, d 'de' MMMM". When in doubt, returns it all.
function semAno(padrao) {
    // quoted text, fields (dddd, MMMM, yyyy) and loose characters
    const partes = padrao.match(/'(?:[^']|'')*'|d+|M+|y+|[^]/g) || [];
    const campo = parte => /^[dMy]/.test(parte);
    const anos = partes.filter(parte => parte[0] === "y").length;
    const ano = partes.findIndex(parte => parte[0] === "y");
    if (anos !== 1) {
        return padrao;
    }

    let antes = ano - 1; // the field before the year, or -1
    while (antes >= 0 && !campo(partes[antes])) {
        antes--;
    }
    let depois = ano + 1; // the next field, or the end
    while (depois < partes.length && !campo(partes[depois])) {
        depois++;
    }

    const semana = parte => /^d{3,}$/.test(parte);
    let resto;
    if (antes < 0) {
        // "yyyy年M月d日dddd": the year opens the date and takes everything up to the next field.
        resto = partes.slice(depois);
    } else if (depois === partes.length) {
        // "d MMMM yyyy 'г'.": the year closes the date, taking the link before and whatever
        // follows.
        resto = partes.slice(0, fimDoCampo(partes, antes, ano));
    } else if (semana(partes[antes]) && /^[\s,،、]*$/.test(partes.slice(antes + 1, ano).join(""))) {
        // "dddd, yyyy. 'gada' d. MMMM": the year opens the date, after the weekday. A word
        // between
        // the two may belong to the year, and then there's no way to know what to cut.
        resto = partes.slice(0, ano).concat(partes.slice(depois));
    } else if (semana(partes[depois])) {
        // "d MMMM yyyy, dddd": the year closes the date, before the weekday.
        const ligacao = partes.slice(ano + 1, depois).join("").match(/[,،、]?\s*$/)[0];
        resto = partes.slice(0, fimDoCampo(partes, antes, ano)).concat(ligacao, partes.slice(depois));
    } else {
        return padrao;
    }

    const temDiaEMes = resto.some(p => /^d{1,2}$/.test(p)) && resto.some(p => p[0] === "M");
    return temDiaEMes ? resto.join("") : padrao;
}

// Where field i ends, including whatever is glued to it, as in "d日" or "MMMM'ren'". A comma,
// slash, hyphen or space is already the link to the year.
function fimDoCampo(partes, i, limite) {
    let fim = i + 1;
    while (fim < limite && !/^[\s,،、⹁\/-]/.test(partes[fim])) {
        fim++;
    }
    return fim;
}
