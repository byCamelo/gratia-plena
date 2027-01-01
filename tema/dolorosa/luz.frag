#version 440
// What brings the Dolorosa to life. No made-up light: only what's already in the photo
// changes, and just a little.
//   the haze on the left slides slowly, and the dust in it floats around;
//   a wide, faint shadow passes over the figure, like a cloud.
// Everything repeats in "volta" (0 to 1 in 15 minutes), so no jumps and no precision loss.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float volta;
    float movimento;   // 0 = standing still
    vec4 tom;          // the tint of the hour
};
layout(binding = 1) uniform sampler2D foto;
layout(binding = 2) uniform sampler2D mapa;

const float TAU = 6.28318530718;

float acaso(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * .1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

float nevoa(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * f * (f * (f * 6. - 15.) + 10.);
    return mix(mix(acaso(i), acaso(i + vec2(1, 0)), f.x),
               mix(acaso(i + vec2(0, 1)), acaso(i + vec2(1, 1)), f.x), f.y);
}

// One speck per cell, in half of them. p is in pixels, on a screen 1080 tall.
float poeira(vec2 p, float lado, float raio, float semente) {
    vec2 c = floor(p / lado), f = p / lado - c;
    float a = acaso(c + semente), b = acaso(c + semente + 17.3), s = acaso(c + semente + 41.7);
    float n = 18. + floor(a * 14.);
    vec2 onde = .5 + .27 * vec2(sin(TAU * (volta * n + b)), cos(TAU * (volta * (n + 5.) + a)));
    float d = length(f - onde) * lado;
    float pisca = .5 + .5 * sin(TAU * (volta * (60. + floor(b * 50.)) + s));
    return step(.5, s) * (.35 + .65 * a) * pisca * smoothstep(raio, raio * .15, d);
}

void main() {
    vec3 cor = texture(foto, qt_TexCoord0).rgb;
    vec2 m = texture(mapa, qt_TexCoord0).rg;
    float fora = 1. - m.r;
    vec2 p = qt_TexCoord0 * vec2(1920., 1080.);

    float g = TAU * volta;
    vec2 giro = vec2(cos(g), sin(g));
    float n = .65 * nevoa(p / 620. + giro * 2.6) + .35 * nevoa(p / 270. - giro.yx * 3.4 + 9.);
    float penumbra = 1. + (n - .5) * .85;

    float nuvem = nevoa(p / 1500. + giro.yx * 5. + 31.);
    float sopro = .5 * sin(g * 61.) + .5 * sin(g * 47. + 1.7);
    float figura = 1. + (nuvem - .5) * .13 + sopro * .012;

    cor *= mix(1., mix(figura, penumbra, fora), movimento);

    float graos = poeira(p + giro * 700., 118., 1.7, 3.) + .7 * poeira(p - giro.yx * 460. + 50., 83., 1.25, 71.);
    cor += vec3(.62, .74, .92) * graos * m.g * fora * .34 * movimento;

    cor *= tom.rgb;
    // Fixed dithering, smaller than one color level. Without it the dark areas move in steps.
    cor += (acaso(p + .5) + acaso(p + 61.5) - 1.) / 255.;
    fragColor = vec4(cor, 1.) * qt_Opacity;
}
