// Makes a photo four times bigger with the Real-ESRGAN model, on the CPU and piece by piece.
// Needs ncnn-devel and the model files (realesrgan-x4plus.param and .bin), from
// github.com/xinntao/Real-ESRGAN/releases. For the Dolorosa it takes some 15 minutes.
//
//   gcc -O2 ampliar.c -o ampliar -lncnn
//   magick original.webp photo.ppm
//   ./ampliar realesrgan-x4plus.param realesrgan-x4plus.bin photo.ppm big.ppm THREADS
//   magick photo.ppm -filter Lanczos -resize '3840x2160!' plain.ppm
//   magick big.ppm -filter Lanczos -resize '3840x2160!' big4k.ppm
//   magick plain.ppm big4k.ppm -define compose:args=80 -compose blend -composite \
//       -quality 93 -define webp:method=6 ampliada.webp
//
// The last step keeps 20% of the original: its grain and tones are still the photo's own.
#include <ncnn/c_api.h>
#include <stdio.h>
#include <stdlib.h>

// Each piece goes in with some of its neighbors around, or the seams would show.
enum { LADO = 256, SOBRA = 48, VEZES = 4 };

static int preso(int v, int n) { return v < 0 ? 0 : v >= n ? n - 1 : v; }

static void ampliar_pedaco(ncnn_net_t rede, const unsigned char *foto, unsigned char *saida,
                           int largura, int altura, int px, int py) {
    int l = px + LADO > largura ? largura - px : LADO;
    int a = py + LADO > altura ? altura - py : LADO;
    int com_sobra = l + 2 * SOBRA;
    ncnn_mat_t entrada = ncnn_mat_create_3d(com_sobra, a + 2 * SOBRA, 3, 0), grande = 0;
    for (int canal = 0; canal < 3; canal++) {
        float *p = ncnn_mat_get_channel_data(entrada, canal);
        for (int y = 0; y < a + 2 * SOBRA; y++)
            for (int x = 0; x < com_sobra; x++)
                p[y * com_sobra + x] = foto[(preso(py + y - SOBRA, altura) * largura
                                             + preso(px + x - SOBRA, largura)) * 3 + canal] / 255.f;
    }
    ncnn_extractor_t passada = ncnn_extractor_create(rede);
    ncnn_extractor_input(passada, "data", entrada);
    if (ncnn_extractor_extract(passada, "output", &grande)) {
        fprintf(stderr, "Erro: o modelo não respondeu.\n");
        exit(1);
    }
    int passo = ncnn_mat_get_w(grande);
    for (int canal = 0; canal < 3; canal++) {
        const float *p = ncnn_mat_get_channel_data(grande, canal);
        for (int y = 0; y < a * VEZES; y++)
            for (int x = 0; x < l * VEZES; x++) {
                float v = p[(y + SOBRA * VEZES) * passo + x + SOBRA * VEZES] * 255 + .5f;
                size_t onde = (size_t)(py * VEZES + y) * largura * VEZES + px * VEZES + x;
                saida[onde * 3 + canal] = v < 0 ? 0 : v > 255 ? 255 : v;
            }
    }
    ncnn_extractor_destroy(passada);
    ncnn_mat_destroy(entrada);
    ncnn_mat_destroy(grande);
}

int main(int argc, char **argv) {
    int largura, altura;
    FILE *arquivo = argc == 6 ? fopen(argv[3], "rb") : NULL;
    if (!arquivo || fscanf(arquivo, "P6 %d %d 255", &largura, &altura) != 2) {
        fprintf(stderr, "Uso: %s modelo.param modelo.bin foto.ppm saida.ppm linhas\n", argv[0]);
        return 1;
    }
    fgetc(arquivo);
    size_t pontos = (size_t)largura * altura;
    unsigned char *foto = malloc(pontos * 3), *saida = malloc(pontos * 3 * VEZES * VEZES);
    if (!foto || !saida || fread(foto, 3, pontos, arquivo) != pontos)
        return 1;
    fclose(arquivo);

    ncnn_option_t opcoes = ncnn_option_create();
    ncnn_option_set_num_threads(opcoes, atoi(argv[5]));
    ncnn_option_set_use_vulkan_compute(opcoes, 0);
    ncnn_net_t rede = ncnn_net_create();
    ncnn_net_set_option(rede, opcoes);
    if (ncnn_net_load_param(rede, argv[1]) || ncnn_net_load_model(rede, argv[2]))
        return 1;
    for (int y = 0; y < altura; y += LADO)
        for (int x = 0; x < largura; x += LADO)
            ampliar_pedaco(rede, foto, saida, largura, altura, x, y);

    arquivo = fopen(argv[4], "wb");
    if (!arquivo)
        return 1;
    fprintf(arquivo, "P6\n%d %d\n255\n", largura * VEZES, altura * VEZES);
    fwrite(saida, 3, pontos * VEZES * VEZES, arquivo);
    return fclose(arquivo) != 0;
}
