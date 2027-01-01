// Creates the mini player's panel at the top of the screen. Runs inside Plasma, through
// evaluateScript. If some panel already has the player, it does nothing.
(function () {
    const ID = "gratiaplena.player";
    if (panels().some(p => p.widgets(ID).length > 0)) {
        return;
    }
    const painel = new Panel;
    painel.location = "top";
    painel.height = 112;
    painel.lengthMode = "fit";
    painel.alignment = "center";
    painel.floating = true;
    painel.opacity = "translucent";
    painel.hiding = "autohide";
    painel.addWidget(ID);
})();
