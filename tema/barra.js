// Sets up the bottom panel. Runs inside Plasma itself, through evaluateScript.
// Finds widgets by type and, if there's no bottom panel, does nothing.
(function () {
    const PREFIXO = "org.kde.plasma.";
    const RELOGIO = "gratiaplena.relogio";
    const MENU = "gratiaplena.menu";
    const barra = panels().filter(p => p.location === "bottom")[0];
    if (!barra) {
        print("SEM_BARRA");
        return;
    }
    const achar = nome => barra.widgets(PREFIXO + nome);

    barra.height = 48;
    barra.lengthMode = "fit"; // grows with the open apps
    barra.alignment = "center";
    barra.floating = true;
    barra.opacity = "translucent";

    if (barra.widgets().length > 0) {
        organizar();
    }

    achar("showdesktop").forEach(area => {
        area.currentConfigGroup = ["General"];
        area.writeConfig("icon", "gratia-plena-area");
    });
    // Menu, apps, tray and clock together. At the end, the button that shows the desktop.
    function organizar() {
        const sobram = ["panelspacer", "pager", "marginsseparator", "digitalclock", "kickoff"];
        const conhecidos = sobram.concat(
            ["icontasks", "systemtray", "showdesktop"])
            .map(nome => PREFIXO + nome).concat(RELOGIO, MENU);
        const outros = barra.widgets()
            .filter(w => !conhecidos.includes(w.type))
            .sort((a, b) => a.index - b.index);

        const area = achar("showdesktop");
        if (area.length === 0) {
            area.push(barra.addWidget(PREFIXO + "showdesktop"));
        }

        // My clock takes the place of Plasma's clock, if there was one.
        const relogio = barra.widgets(RELOGIO);
        if (relogio.length === 0 && achar("digitalclock").length > 0) {
            relogio.push(barra.addWidget(RELOGIO));
        }

        // Same thing with the menu, which also inherits the favorites.
        const menu = barra.widgets(MENU);
        if (menu.length === 0 && achar("kickoff").length > 0) {
            const novo = barra.addWidget(MENU);
            novo.currentConfigGroup = ["General"];
            novo.writeConfig("cliente",
                "org.kde.plasma.kickoff.favorites.instance-" + achar("kickoff")[0].id);
            menu.push(novo);
        }

        const ordem = menu.concat(
            achar("icontasks"), outros, achar("systemtray"), relogio, area);
        // Back to front, always inserting at the start. Plasma won't put a widget in the last
        // position, and a newborn one doesn't even have a position yet.
        if (ordem.some((w, i) => w.index !== i)) {
            ordem.reverse().forEach(w => { w.index = 0; });
        }
        sobram.forEach(nome => achar(nome).forEach(w => w.remove()));
    }
})();
