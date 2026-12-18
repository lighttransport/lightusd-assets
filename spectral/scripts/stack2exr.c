/* stack2exr: raw float32 spectral cube -> spectral OpenEXR.
 *   stack2exr <raw.f32> <W> <H> <N> <wl0_nm> <step_nm> <out.exr> [fourier [ac_bits [ac_bits_last [jxl_mantissa_bits]]] | reflective]
 * raw layout [wavelength][y][x], little-endian float32 (what the convert_*.py scripts write).
 * Plain mode writes the bands as an emissive spectral image (ZIP); `reflective` writes them as reflectance (T.<wl>nm). `fourier` writes the Fourier-
 * coefficient layout (Fichet & Peters) which is much smaller for smooth spectra. ac_bits (1..14, 0 = float) and
 * ac_bits_last quantise the AC coefficients (lossy). With a build that has JPEG XL (default here) the layout is stored
 * with EXR_COMPRESSION_JXL; jxl_mantissa_bits >= 1 additionally rounds float channels to that many mantissa bits before
 * lossless JXL coding (the lossy variant of TinyEXR's nanojpxl). Without JXL it falls back to HTJ2K.
 * Build: scripts/build_encoder.sh (also builds this tool). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "exr.h"
int main(int argc, char **argv) {
    if (argc < 8) { fprintf(stderr, "usage: %s raw W H N wl0 step out.exr [fourier]\n", argv[0]); return 2; }
    int W = atoi(argv[2]), H = atoi(argv[3]), N = atoi(argv[4]);
    float wl0 = (float)atof(argv[5]), step = (float)atof(argv[6]);
    size_t n = (size_t)W * H * N;
    float *raw = malloc(n * sizeof(float)), *wl = malloc(N * sizeof(float));
    FILE *f = fopen(argv[1], "rb");
    if (!f || fread(raw, sizeof(float), n, f) != n) { fprintf(stderr, "cannot read %zu floats\n", n); return 1; }
    fclose(f);
    for (int i = 0; i < N; ++i) wl[i] = wl0 + step * i;
    exr_image img; memset(&img, 0, sizeof img);
    exr_result e;
    if (argc > 8 && !strcmp(argv[8], "fourier")) {
        exr_spectral_image src; memset(&src, 0, sizeof src); /* borrowed buffers: do not exr_spectral_image_free */
        src.width = W; src.height = H; src.type = EXR_SPECTRUM_EMISSIVE; src.num_wavelengths = N;
        src.wavelengths = wl; src.stokes[0] = raw;
        exr_spectral_fourier_params prm; exr_spectral_fourier_default_params(&prm);
        if (argc > 9) prm.ac_bits = atoi(argv[9]);
        prm.ac_bits_last = argc > 10 ? atoi(argv[10]) : prm.ac_bits;
        int mant = argc > 11 ? atoi(argv[11]) : 0;
        e = exr_spectral_fourier_setup(NULL, &src, &prm, &img);
        if (e != EXR_SUCCESS) { fprintf(stderr, "fourier setup %d\n", (int)e); return 1; }
#ifdef EXR_ENABLE_JXL_ENCODE
        if (mant > 0 && img.num_parts > 0) exr_header_set_int_attribute(NULL, &img.parts[0].header, EXR_ATTR_JXL_MANTISSA_BITS, mant);
        e = exr_save_to_file(argv[7], &img, EXR_COMPRESSION_JXL);
#else
        (void)mant;
        e = exr_save_to_file(argv[7], &img, EXR_COMPRESSION_HTJ2K256);
#endif
    } else if (argc > 8 && !strcmp(argv[8], "reflective")) {
        e = exr_spectral_setup_reflective(NULL, W, H, N, wl, raw, NULL, &img);
        if (e != EXR_SUCCESS) { fprintf(stderr, "setup %d\n", (int)e); return 1; }
        e = exr_save_to_file(argv[7], &img, EXR_COMPRESSION_ZIP);
    } else {
        e = exr_spectral_setup_emissive(NULL, W, H, N, wl, raw, "W.m^-2.sr^-1.nm^-1 (as in source)", &img);
        if (e != EXR_SUCCESS) { fprintf(stderr, "setup %d\n", (int)e); return 1; }
        e = exr_save_to_file(argv[7], &img, EXR_COMPRESSION_ZIP);
    }
    if (e != EXR_SUCCESS) { fprintf(stderr, "save %d\n", (int)e); return 1; }
    exr_image_free(&img);
    return 0;
}
