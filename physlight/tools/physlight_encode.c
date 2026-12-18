/* physlight_encode: encode sampled spectra with the EXT-004 forms and write a spectral EXR.
 *
 * input (text): line 1 "<name> <scale> <refl 0|1> <nchannels> <nwl>", line 2 the wavelengths,
 * then <nchannels> lines "<label> v0 v1 ...". Values are divided by <scale> (peak) first.
 * output: <out.exr> (one 1 x nchannels spectral image, raw bands, scale in units string) and one
 * report line per channel on stdout:
 *   label form nknots cosine8_max_err chosen_max_err c0 .. c7
 * Build: see convert_physlight.py (links lightrt/examples/mtlxrender spectrum_fit.c and tinyexr). */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "exr.h"
#include "spectrum_fit.h"

int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: %s in.txt out.exr [abs_tol]\n", argv[0]); return 2; }
    FILE *f = fopen(argv[1], "r");
    if (!f) return 2;
    char name[256]; float scale; int refl, nc, nw;
    if (fscanf(f, "%255s %f %d %d %d", name, &scale, &refl, &nc, &nw) != 5) return 2;
    float *wl = malloc(sizeof(float) * nw), *v = malloc(sizeof(float) * nw * nc);
    for (int i = 0; i < nw; ++i) if (fscanf(f, "%f", &wl[i]) != 1) return 2;
    char (*label)[64] = malloc(64 * nc);
    for (int c = 0; c < nc; ++c) {
        if (fscanf(f, "%63s", label[c]) != 1) return 2;
        for (int i = 0; i < nw; ++i) {
            if (fscanf(f, "%f", &v[c * nw + i]) != 1) return 2;
            if (!(v[c * nw + i] >= 0.0f) || !isfinite(v[c * nw + i])) { fprintf(stderr, "bad value\n"); return 2; }
        }
    }
    fclose(f);
    float tol = argc > 3 ? (float)atof(argv[3]) : 0.01f;
    SpvBudget b = {tol, 1e9f}; /* absolute error only: sensitivities are not colours */
    for (int c = 0; c < nc; ++c) {
        float t[400], s[400];
        for (int i = 0; i < nw; ++i) s[i] = v[c * nw + i] / scale;
        spv_resample(wl, s, nw, t);
        SpVar var; SpvReport r, r8;
        /* Choose on absolute error: the library's fallback tie-break uses CIEDE2000, which is not
         * meaningful for sensitivities and emission. */
        SpVar v8, vc; SpvReport rc;
        spv_fit_auto(t, refl, b, SPV_MAXK, 1, 0, &v8, &r8);   /* cosine-8 only */
        spv_fit_auto(t, refl, b, SPV_MAXK, 0, 1, &vc, &rc);   /* knot curve only */
        if (r8.max_abs <= tol || r8.max_abs <= rc.max_abs) { var = v8; r = r8; } else { var = vc; r = rc; }
        printf("%s %s %d %.5f %.5f", label[c], var.kind == SPV_S8 ? "cosine8" : "knots",
               var.kind == SPV_S8 ? 0 : r.nknots, r8.max_abs, r.max_abs);
        for (int k = 0; k < 8; ++k) printf(" %.6f", var.kind == SPV_S8 ? var.s8[k] : 0.0f);
        printf("\n");
    }
    /* raw bands, [wavelength][pixel]; pixel = channel */
    float *samples = malloc(sizeof(float) * nw * nc);
    for (int i = 0; i < nw; ++i) for (int c = 0; c < nc; ++c) samples[i * nc + c] = v[c * nw + i] / scale;
    char units[128]; snprintf(units, sizeof units, "relative; scale=%.9g", scale);
    exr_image img; memset(&img, 0, sizeof img);
    exr_result e = refl ? exr_spectral_setup_reflective(NULL, nc, 1, nw, wl, samples, units, &img)
                        : exr_spectral_setup_emissive(NULL, nc, 1, nw, wl, samples, units, &img);
    if (e != EXR_SUCCESS) { fprintf(stderr, "setup failed %d\n", (int)e); return 1; }
    e = exr_save_to_file(argv[2], &img, EXR_COMPRESSION_ZIP);
    if (e != EXR_SUCCESS) { fprintf(stderr, "save failed %d\n", (int)e); return 1; }
    exr_image_free(&img);
    return 0;
}
