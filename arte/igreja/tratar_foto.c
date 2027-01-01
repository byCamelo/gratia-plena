// Gives the lock screen's church the theme's colors. Just color and tone, no made-up light.
// Usage: tratar_foto photo.ppm output.ppm
// Called by gerar_igreja.sh, which prepares the input, at 1920x1080.
#include "../foto_comum.h"

enum { LARGURA = 1920, ALTURA = 1080 };

int main(int argc, char **argv) {
    if (argc != 3) {
        fprintf(stderr, "Uso: %s foto.ppm saida.ppm\n", argv[0]);
        return 1;
    }
    unsigned char *foto = ler(argv[1], 3, LARGURA, ALTURA);
    FILE *saida = criar(argv[2], LARGURA, ALTURA);

    for (int i = 0; i < LARGURA * ALTURA; i++) {
        Cor cor = { foto[i * 3] / 255.f, foto[i * 3 + 1] / 255.f, foto[i * 3 + 2] / 255.f };

        // the reddish marble goes blue; the gold and the painted robes barely change
        float l = luz(cor), dourado = suave(.05f, .16f, cor.g - cor.b), vermelho = cor.r - cor.g;
        float marmore = suave(.015f, .09f, vermelho) * (1 - dourado)
            * (1 - .6f * suave(.18f, .40f, vermelho));
        float azul = fmaxf(cor.b, l * 1.38f);
        cor = (Cor){ cor.r + (l * .86f - cor.r) * marmore * .72f,
                     cor.g + (l * .97f - cor.g) * marmore * .6f,
                     cor.b + (azul - cor.b) * marmore * .7f };

        float sombra = (1 - suave(.05f, .40f, l)) * (1 - dourado);
        cor = puxar(cor, l, .80f, 1, 1.42f, sombra * .35f, 0, sombra * .35f);

        // a bit darker, mostly in the highlights
        float brilho = .90f - .16f * suave(.35f, 1, luz(cor));
        cor = (Cor){ cor.r * brilho, cor.g * brilho, cor.b * brilho };

        // cold blues and grays go to the palette's navy, only deeper
        l = luz(cor);
        float quente = suave(0, .10f, (cor.r + cor.g) * .5f - cor.b), frio = 1 - quente;
        float azulado = suave(0, .09f, cor.b - cor.r), claro = suave(.22f, .62f, l);
        float quanto = frio * (.30f + .60f * azulado) * (1 - .35f * claro);
        float fundo = l * (1 - frio * (.26f + .24f * azulado) * (1 - .45f * claro));
        cor = puxar(cor, fundo, .60f + .22f * claro, .99f, 1.72f - .36f * claro,
                    quanto, quanto, quanto);

        // cold things go down further, light ones more than shadows; the gold hardly moves
        float escuro = 1 - frio * (.34f + .14f * suave(.06f, .40f, luz(cor))) - quente * .10f;
        cor = (Cor){ cor.r * escuro * (1 - .06f * frio), cor.g * escuro * (1 - .02f * frio),
                     cor.b * escuro };

        gravar_com_grao(saida, preto_do_tema(cor));
    }
    return fclose(saida) != 0;
}
