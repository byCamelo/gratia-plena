// Gives the lock screen's church the theme's colors. Just color and tone, no made-up light.
// Usage: tratar_foto photo.ppm blurred_photo.ppm output.ppm
// Called by gerar_igreja.sh, which prepares the inputs, at 3840x2160.
#include "../foto_comum.h"

enum { LARGURA = 3840, ALTURA = 2160 };

static Cor cor_em(const unsigned char *foto, int i) {
    return (Cor){ foto[i * 3] / 255.f, foto[i * 3 + 1] / 255.f, foto[i * 3 + 2] / 255.f };
}

// What each pixel gets depends on guia, the same spot in the blurred photo. Deciding pixel by
// pixel brought out the little squares of the photo's compression, up in the dome.
static Cor tratar(Cor cor, Cor *guia) {
    Cor alvos[2] = { cor, *guia };

    // the reddish marble goes blue; the gold and the painted robes barely change
    float l = luz(*guia), dourado = suave(.05f, .16f, guia->g - guia->b);
    float vermelho = guia->r - guia->g;
    float marmore = suave(.015f, .09f, vermelho) * (1 - dourado)
        * (1 - .6f * suave(.18f, .40f, vermelho));
    float sombra = (1 - suave(.05f, .40f, l)) * (1 - dourado);
    // a bit darker, mostly in the highlights
    for (int i = 0; i < 2; i++) {
        Cor c = alvos[i];
        float propria = luz(c), azul = fmaxf(c.b, propria * 1.38f);
        c = (Cor){ c.r + (propria * .86f - c.r) * marmore * .72f,
                   c.g + (propria * .97f - c.g) * marmore * .6f,
                   c.b + (azul - c.b) * marmore * .7f };
        c = puxar(c, propria, .80f, 1, 1.42f, sombra * .35f, 0, sombra * .35f);
        float brilho = .90f - .16f * suave(.35f, 1, luz(c));
        alvos[i] = (Cor){ c.r * brilho, c.g * brilho, c.b * brilho };
    }

    // cold blues and grays go to the palette's navy, only deeper
    Cor media = alvos[1];
    float quente = suave(0, .10f, (media.r + media.g) * .5f - media.b), frio = 1 - quente;
    float azulado = suave(0, .09f, media.b - media.r), claro = suave(.22f, .62f, luz(media));
    float quanto = frio * (.30f + .60f * azulado) * (1 - .35f * claro);
    float fundo = 1 - frio * (.26f + .24f * azulado) * (1 - .45f * claro);
    Cor c = alvos[0];
    c = puxar(c, luz(c) * fundo, .60f + .22f * claro, .99f, 1.72f - .36f * claro,
              quanto, quanto, quanto);

    // cold things go down further, light ones more than shadows; the gold hardly moves
    float escuro = 1 - frio * (.34f + .14f * suave(.06f, .40f, luz(c))) - quente * .10f;
    return (Cor){ c.r * escuro * (1 - .06f * frio), c.g * escuro * (1 - .02f * frio),
                  c.b * escuro };
}

int main(int argc, char **argv) {
    if (argc != 4) {
        fprintf(stderr, "Usage: %s photo.ppm blurred_photo.ppm output.ppm\n", argv[0]);
        return 1;
    }
    unsigned char *foto = ler(argv[1], 3, LARGURA, ALTURA);
    unsigned char *borrada = ler(argv[2], 3, LARGURA, ALTURA);
    FILE *saida = criar(argv[3], LARGURA, ALTURA);
    for (int i = 0; i < LARGURA * ALTURA; i++) {
        Cor guia = cor_em(borrada, i);
        gravar_com_grao(saida, preto_do_tema(tratar(cor_em(foto, i), &guia)));
    }
    return fclose(saida) != 0;
}
