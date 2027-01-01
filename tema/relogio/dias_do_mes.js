.pragma library

// A month's grid: six weeks, starting on whatever day each language starts the week.
// "mes" goes from 0 to 11 and may go past that; in "primeiro", 0 is Sunday.
function grade(ano, mes, primeiro) {
    const comeco = new Date(ano, mes, 1);
    const recuo = (comeco.getDay() - primeiro + 7) % 7;
    const dias = [];
    for (let i = 0; i < 42; i++) {
        const d = new Date(comeco.getFullYear(), comeco.getMonth(), 1 - recuo + i);
        dias.push({
            ano: d.getFullYear(), mes: d.getMonth(), dia: d.getDate(),
            fora: d.getMonth() !== comeco.getMonth(), domingo: d.getDay() === 0,
        });
    }
    return dias;
}
