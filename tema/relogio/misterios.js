.pragma library
// Which mysteries of the rosary belong to each day of the week, Sunday first. The names are the
// ones in textos_do_rosario.js.
var DA_SEMANA = ["gloriosos", "gozosos", "dolorosos", "gloriosos", "luminosos", "dolorosos",
                 "gozosos"];

function doDia(quando) {
    return DA_SEMANA[quando.getDay()];
}
