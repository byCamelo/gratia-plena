// What both photos share: the curves, and reading and writing PGM/PPM files.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct { float r, g, b; } Cor;

static inline float limitar(float v) { return v < 0 ? 0 : v > 1 ? 1 : v; }

static inline float suave(float de, float ate, float x) {
    x = limitar((x - de) / (ate - de));
    return x * x * (3 - 2 * x);
}

static inline float luz(Cor c) { return .2126f * c.r + .7152f * c.g + .0722f * c.b; }

// Pulls a color towards another one with luminance l and the given r:g:b ratio.
static inline Cor puxar(Cor c, float l, float r, float g, float b,
                        float quanto_r, float quanto_g, float quanto_b) {
    return (Cor){ c.r + (l * r - c.r) * quanto_r, c.g + (l * g - c.g) * quanto_g,
                  c.b + (l * b - c.b) * quanto_b };
}

// The photo's black becomes the palette's "void", 07090E.
static inline Cor preto_do_tema(Cor c) {
    return (Cor){ .0275f + c.r * .9725f, .0353f + c.g * .9647f, .0549f + c.b * .9451f };
}

static inline float sorteio(void) { return rand() / (float)RAND_MAX; }

// Grain smaller than one color level. Without it the dark areas are full of bands.
static inline void gravar_com_grao(FILE *saida, Cor c) {
    float grao = (sorteio() + sorteio() - 1) * .004f;
    unsigned char pixel[3] = { limitar(c.r + grao) * 255 + .5f, limitar(c.g + grao) * 255 + .5f,
                               limitar(c.b + grao) * 255 + .5f };
    fwrite(pixel, 1, 3, saida);
}

static unsigned char *ler(const char *nome, int canais, int largura, int altura) {
    FILE *arquivo = fopen(nome, "rb");
    char tipo[3];
    int l, a, maximo;
    if (!arquivo || fscanf(arquivo, "%2s %d %d %d", tipo, &l, &a, &maximo) != 4
        || l != largura || a != altura || maximo != 255) {
        fprintf(stderr, "Erro: %s não é um PNM de %dx%d.\n", nome, largura, altura);
        exit(1);
    }
    fgetc(arquivo);
    size_t tamanho = (size_t)l * a * canais;
    unsigned char *dados = malloc(tamanho);
    if (!dados || fread(dados, 1, tamanho, arquivo) != tamanho) {
        fprintf(stderr, "Erro: %s está incompleto.\n", nome);
        exit(1);
    }
    fclose(arquivo);
    return dados;
}

static FILE *criar(const char *nome, int largura, int altura) {
    FILE *arquivo = fopen(nome, "wb");
    if (!arquivo) {
        perror(nome);
        exit(1);
    }
    fprintf(arquivo, "P6\n%d %d\n255\n", largura, altura);
    return arquivo;
}
