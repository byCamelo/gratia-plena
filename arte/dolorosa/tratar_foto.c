// Gives the Dolorosa the theme's colors. Just color, one line erased and the Fedora logo.
// I tried adding light and a crown and it looked fake, so no made-up light.
// Usage: tratar_foto photo.ppm blurred_photo.ppm figure.pgm fedora.pgm output.ppm
// Called by gerar_dolorosa.sh, which prepares the inputs, all of them 3840x2160. The measures
// below were taken on the 1920x1080 version, so they go through ESCALA.
#include "../foto_comum.h"

enum { ESCALA = 2, LARGURA = 1920 * ESCALA, ALTURA = 1080 * ESCALA };
static const float DESLOCAMENTO = 100 * ESCALA;    // shifts the scene right, so the veil leaves the center
static const float FIM_DO_ESTICADO = 800 * ESCALA; // up to here the haze on the left stretches to cover the gap
static const float OPACIDADE_DA_MARCA = .24f;

// Wipes the bright line on the wall, above the veil, by joining the colors on both sides.
static void apagar_risco(unsigned char *foto) {
    enum { ESQUERDA = 1186 * ESCALA, DIREITA = 1219 * ESCALA, FIM = 176 * ESCALA,
           MEDIA = 8 * ESCALA };
    for (int y = 0; y < FIM; y++) {
        float forca = 1 - suave(156 * ESCALA, 174 * ESCALA, y);
        unsigned char *linha = foto + y * LARGURA * 3;
        for (int canal = 0; canal < 3; canal++) {
            float esquerda = 0, direita = 0;
            for (int i = 0; i < MEDIA; i++) {
                esquerda += linha[(ESQUERDA - i) * 3 + canal] / (float)MEDIA;
                direita += linha[(DIREITA + i) * 3 + canal] / (float)MEDIA;
            }
            for (int x = ESQUERDA; x <= DIREITA; x++) {
                float parede = esquerda
                    + (direita - esquerda) * (x - ESQUERDA) / (float)(DIREITA - ESQUERDA);
                unsigned char *pixel = &linha[x * 3 + canal];
                *pixel += (parede - *pixel) * forca;
            }
        }
    }
}

static Cor cor_em(const unsigned char *foto, float x, int y) {
    int coluna = x, seguinte = coluna < LARGURA - 1 ? coluna + 1 : coluna;
    float resto = x - coluna, cor[3];
    for (int canal = 0; canal < 3; canal++)
        cor[canal] = (foto[(y * LARGURA + coluna) * 3 + canal] * (1 - resto)
                      + foto[(y * LARGURA + seguinte) * 3 + canal] * resto) / 255.f;
    return (Cor){ cor[0], cor[1], cor[2] };
}

int main(int argc, char **argv) {
    if (argc != 6) {
        fprintf(stderr, "Uso: %s foto.ppm foto_borrada.ppm figura.pgm fedora.pgm saida.ppm\n",
                argv[0]);
        return 1;
    }
    unsigned char *foto = ler(argv[1], 3, LARGURA, ALTURA);
    unsigned char *borrada = ler(argv[2], 3, LARGURA, ALTURA);
    unsigned char *figura = ler(argv[3], 1, LARGURA, ALTURA);
    unsigned char *marca = ler(argv[4], 1, LARGURA, ALTURA);
    apagar_risco(foto);
    apagar_risco(borrada);
    FILE *saida = criar(argv[5], LARGURA, ALTURA);

    for (int y = 0; y < ALTURA; y++) {
        for (int x = 0; x < LARGURA; x++) {
            float esticado = x < FIM_DO_ESTICADO ? 1 - x / FIM_DO_ESTICADO : 0;
            float origem = x - DESLOCAMENTO * (1 - esticado * esticado);
            Cor cor = cor_em(foto, origem, y), em_volta = cor_em(borrada, origem, y);

            // the reddish wood in the background becomes night blue, only outside the figure
            int coluna = origem < 0 ? 0 : (int)origem;
            float fundo = (1 - suave(.07f, .16f, luz(em_volta)))
                * (1 - figura[y * LARGURA + coluna] / 255.f);
            float madeira = limitar((em_volta.r - em_volta.b * .72f) * 45) * fundo;
            cor = puxar(cor, luz(cor), .62f, .86f, 1.55f, madeira, madeira, madeira);

            // cold shadows go to the theme's blue
            float l = luz(cor);
            float sombra = (1 - suave(.05f, .30f, l)) * limitar((cor.b - cor.r) * 14 + .25f);
            cor = puxar(cor, l, .70f, 1, 1.62f, sombra * .35f, 0, sombra * .35f);

            // gold and skin, just a touch less warm
            l = luz(cor);
            float saturacao = 1 - .12f * suave(0, .12f, cor.r - cor.b);
            cor = (Cor){ l + (cor.r - l) * saturacao, l + (cor.g - l) * saturacao,
                         l + (cor.b - l) * saturacao };

            cor = preto_do_tema(cor);
            float opacidade = marca[y * LARGURA + x] / 255.f * OPACIDADE_DA_MARCA;
            // the wood behind the logo would show through as reddish stains, so the glass is all blue
            float vidro = limitar(opacidade / OPACIDADE_DA_MARCA * 2.5f);
            cor = puxar(cor, luz(cor), .72f, .98f, 1.60f, vidro, vidro, vidro);
            cor = puxar(cor, 1, .62f, .72f, .92f, opacidade, opacidade, opacidade);
            gravar_com_grao(saida, cor);
        }
    }
    return fclose(saida) != 0;
}
