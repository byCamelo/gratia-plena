.pragma library
// The mysteries of the rosary and the feasts of Our Lady, in the same languages as the Gospel.
var TEXTOS = {
    pt: {
        gozosos: "Mistérios gozosos", dolorosos: "Mistérios dolorosos",
        gloriosos: "Mistérios gloriosos", luminosos: "Mistérios luminosos",
        maeDeDeus: "Santa Maria, Mãe de Deus", lourdes: "Nossa Senhora de Lourdes",
        anunciacao: "Anunciação do Senhor", fatima: "Nossa Senhora de Fátima",
        visitacao: "Visitação de Nossa Senhora", maeDaIgreja: "Maria, Mãe da Igreja",
        coracao: "Imaculado Coração de Maria", carmo: "Nossa Senhora do Carmo",
        neves: "Nossa Senhora das Neves", assuncao: "Assunção de Nossa Senhora",
        rainha: "Nossa Senhora Rainha", natividade: "Natividade de Nossa Senhora",
        nome: "Santíssimo Nome de Maria", dores: "Nossa Senhora das Dores",
        rosario: "Nossa Senhora do Rosário", aparecida: "Nossa Senhora Aparecida",
        apresentacao: "Apresentação de Nossa Senhora", imaculada: "Imaculada Conceição",
        loreto: "Nossa Senhora de Loreto", guadalupe: "Nossa Senhora de Guadalupe"
    },
    en: {
        gozosos: "Joyful mysteries", dolorosos: "Sorrowful mysteries",
        gloriosos: "Glorious mysteries", luminosos: "Luminous mysteries",
        maeDeDeus: "Mary, Mother of God", lourdes: "Our Lady of Lourdes",
        anunciacao: "Annunciation of the Lord", fatima: "Our Lady of Fatima",
        visitacao: "Visitation of Mary", maeDaIgreja: "Mary, Mother of the Church",
        coracao: "Immaculate Heart of Mary", carmo: "Our Lady of Mount Carmel",
        neves: "Our Lady of the Snows", assuncao: "Assumption of Mary",
        rainha: "Queenship of Mary", natividade: "Nativity of Mary",
        nome: "Most Holy Name of Mary", dores: "Our Lady of Sorrows",
        rosario: "Our Lady of the Rosary", aparecida: "Our Lady of Aparecida",
        apresentacao: "Presentation of Mary", imaculada: "Immaculate Conception",
        loreto: "Our Lady of Loreto", guadalupe: "Our Lady of Guadalupe"
    },
    es: {
        gozosos: "Misterios gozosos", dolorosos: "Misterios dolorosos",
        gloriosos: "Misterios gloriosos", luminosos: "Misterios luminosos",
        maeDeDeus: "Santa María, Madre de Dios", lourdes: "Nuestra Señora de Lourdes",
        anunciacao: "Anunciación del Señor", fatima: "Nuestra Señora de Fátima",
        visitacao: "Visitación de la Virgen María", maeDaIgreja: "María, Madre de la Iglesia",
        coracao: "Inmaculado Corazón de María", carmo: "Nuestra Señora del Carmen",
        neves: "Nuestra Señora de las Nieves", assuncao: "Asunción de la Virgen María",
        rainha: "Santa María Reina", natividade: "Natividad de la Virgen María",
        nome: "Santísimo Nombre de María", dores: "Nuestra Señora de los Dolores",
        rosario: "Nuestra Señora del Rosario", aparecida: "Nuestra Señora de Aparecida",
        apresentacao: "Presentación de la Virgen María", imaculada: "Inmaculada Concepción",
        loreto: "Nuestra Señora de Loreto", guadalupe: "Nuestra Señora de Guadalupe"
    },
    fr: {
        gozosos: "Mystères joyeux", dolorosos: "Mystères douloureux",
        gloriosos: "Mystères glorieux", luminosos: "Mystères lumineux",
        maeDeDeus: "Sainte Marie, Mère de Dieu", lourdes: "Notre-Dame de Lourdes",
        anunciacao: "Annonciation du Seigneur", fatima: "Notre-Dame de Fatima",
        visitacao: "Visitation de la Vierge Marie", maeDaIgreja: "Marie, Mère de l’Église",
        coracao: "Cœur immaculé de Marie", carmo: "Notre-Dame du Mont-Carmel",
        neves: "Notre-Dame des Neiges", assuncao: "Assomption de la Vierge Marie",
        rainha: "La Vierge Marie Reine", natividade: "Nativité de la Vierge Marie",
        nome: "Saint Nom de Marie", dores: "Notre-Dame des Douleurs",
        rosario: "Notre-Dame du Rosaire", aparecida: "Notre-Dame d’Aparecida",
        apresentacao: "Présentation de la Vierge Marie", imaculada: "Immaculée Conception",
        loreto: "Notre-Dame de Lorette", guadalupe: "Notre-Dame de Guadalupe"
    },
    de: {
        gozosos: "Freudenreiche Geheimnisse", dolorosos: "Schmerzhafte Geheimnisse",
        gloriosos: "Glorreiche Geheimnisse", luminosos: "Lichtreiche Geheimnisse",
        maeDeDeus: "Hochfest der Gottesmutter Maria", lourdes: "Unsere Liebe Frau in Lourdes",
        anunciacao: "Verkündigung des Herrn", fatima: "Unsere Liebe Frau von Fátima",
        visitacao: "Mariä Heimsuchung", maeDaIgreja: "Maria, Mutter der Kirche",
        coracao: "Unbeflecktes Herz Mariä", carmo: "Unsere Liebe Frau auf dem Berge Karmel",
        neves: "Maria Schnee", assuncao: "Mariä Aufnahme in den Himmel",
        rainha: "Maria Königin", natividade: "Mariä Geburt",
        nome: "Mariä Namen", dores: "Gedächtnis der Schmerzen Mariens",
        rosario: "Unsere Liebe Frau vom Rosenkranz", aparecida: "Unsere Liebe Frau von Aparecida",
        apresentacao: "Gedenktag Unserer Lieben Frau in Jerusalem", imaculada: "Mariä Empfängnis",
        loreto: "Unsere Liebe Frau von Loreto", guadalupe: "Unsere Liebe Frau in Guadalupe"
    },
    la: {
        gozosos: "Mysteria gaudiosa", dolorosos: "Mysteria dolorosa",
        gloriosos: "Mysteria gloriosa", luminosos: "Mysteria luminosa",
        maeDeDeus: "Sancta Dei Genetrix Maria", lourdes: "Beata Maria Virgo de Lourdes",
        anunciacao: "Annuntiatio Domini", fatima: "Beata Maria Virgo de Fatima",
        visitacao: "Visitatio B. Mariæ Virginis", maeDaIgreja: "Maria, Ecclesiæ Mater",
        coracao: "Immaculatum Cor Mariæ", carmo: "Beata Maria Virgo de Monte Carmelo",
        neves: "Beata Maria Virgo ad Nives", assuncao: "Assumptio B. Mariæ Virginis",
        rainha: "Beata Maria Virgo Regina", natividade: "Nativitas B. Mariæ Virginis",
        nome: "Sanctissimum Nomen Mariæ", dores: "Beata Maria Virgo Perdolens",
        rosario: "Beata Maria Virgo a Rosario", aparecida: "Beata Maria Virgo de Aparecida",
        apresentacao: "Præsentatio B. Mariæ Virginis", imaculada: "Immaculata Conceptio",
        loreto: "Beata Maria Virgo de Loreto", guadalupe: "Beata Maria Virgo de Guadalupe"
    }
};

// "escolhida" is the language from the settings, and "sistema" something like "pt_BR".
function na(escolhida, sistema) {
    return TEXTOS[escolhida] ?? TEXTOS[sistema.slice(0, 2)] ?? TEXTOS.la;
}
