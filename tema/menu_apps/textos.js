.pragma library
// The menu's texts in each language. Anything not listed here gets English.

var TEXTOS = {
    pt: { buscar: "Buscar aplicativos, arquivos e ajustes", favoritos: "Favoritos",
          nada: "Nada encontrado", favoritar: "Pôr nos favoritos ou tirar deles" },
    en: { buscar: "Search apps, files and settings", favoritos: "Favorites",
          nada: "Nothing found", favoritar: "Add to or remove from favorites" },
};

function no(idioma) {
    return TEXTOS[idioma.slice(0, 2)] ?? TEXTOS.en;
}
