/* exrcheck [--dump out.f32] files...: print "<file> <width> <height> <bands> <wl0> <wlN>" for each spectral EXR; exit 1 if any fails to load. */
#include <stdio.h>
#include <string.h>
#include "exr.h"
int main(int argc, char **argv) {
    int bad = 0, a0 = 1; const char *dump = NULL;
    if (argc > 2 && !strcmp(argv[1], "--dump")) { dump = argv[2]; a0 = 3; }
    for (int a = a0; a < argc; a++) {
        exr_spectral_image im;
        if (exr_spectral_load_from_file(argv[a], NULL, &im) != EXR_SUCCESS || !im.stokes[0]) { printf("%s FAIL\n", argv[a]); bad++; continue; }
        printf("%s %d %d %d %g %g\n", argv[a], im.width, im.height, im.num_wavelengths, im.wavelengths[0], im.wavelengths[im.num_wavelengths - 1]);
        if (dump) { FILE *f = fopen(dump, "wb"); fwrite(im.stokes[0], sizeof(float), (size_t)im.num_wavelengths * im.width * im.height, f); fclose(f); }
        exr_spectral_image_free(&im);
    }
    return bad ? 1 : 0;
}
