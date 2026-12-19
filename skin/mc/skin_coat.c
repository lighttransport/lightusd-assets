/* Coated skin reference for the LightBSDF coat factor (EXT-004). Compile with
 *   cc -O2 -fopenmp -I<LightRT>/examples/mtlxrender mc/skin_coat.c -o mc/skin_coat -lm
 * Each input row: photons, seed, skin roughness, view cosine, epidermal depth (cm), absorption and
 * reduced scattering of each layer (as skin_study), then coat roughness, coat ior and a mode:
 *   0  no coat (air | skin), the uncoated reference with the same estimator;
 *   1  physical coat: air | clear coat (ior) | skin; the coat-skin interface sees ior / n_skin;
 *   2  matched-ior coat: as 1, but the skin interface keeps 1 / n_skin as LightBSDF assumes.
 * Both interfaces are GGX Smith microsurfaces walked with LightRT's lb_walk (alpha = lb_alpha, so a
 * roughness of 0 is the 1/64 floor LightBSDF also uses). The coat is clear, infinitely thin and
 * non-absorbing; the skin layers are skin_mcn.c's (HG g = 0.8, smooth internal boundary).
 * Output per row: skin return (photons that entered the skin and left upwards), its squared-weight
 * mean, and the reflection that never entered the skin (coat and skin-interface highlights). */
#define SKIN_STUDY
#include <inttypes.h>
#include "skin_mcn.c"

/* One rough interface between the medium the photon is in (n_inc) and the next one (n_tr), with the
 * tissue convention +z = downward. Returns 0 if the walk gave up. *down tells the direction after. */
static int iface(Rng *r, double rough, double n_inc, double n_tr, double *ux, double *uy, double *uz) {
    uint32_t seed = (uint32_t)rnext(r);
    LbWalk w;
    int going_down = *uz > 0;
    LbV v = lb_normalize(lb_v(-*ux, -*uy, fabs(*uz)));
    if (!lb_walk(lb_alpha(rough), n_inc / n_tr, v, &seed, &w)) return 0;
    *ux = w.wi.x; *uy = w.wi.y;
    *uz = going_down ? -w.wi.z : w.wi.z;
    return 1;
}

/* Skin transport from the top of the skin (z = 0) going down, until the photon reaches z = 0 going
 * up (returns 1, weight in *w) or dies (returns 0). Same steps as skin_mcn.c's packet. */
static int skin_walk(const Stack *t, Rng *r, double *w, double *ux, double *uy, double *uz) {
    double x = 0, y = 0, z = 0;
    int l = 0;
    for (int it = 0; it < 400000; ++it) {
        double mut = t->mua[l] + t->mus[l], s = -log(rnd(r)) / mut;
        double zb = *uz > 0 ? t->z0[l + 1] : t->z0[l];
        if (*uz != 0 && isfinite(zb) && (zb - z) / *uz < s) {
            double sb = (zb - z) / *uz; x += *ux * sb; y += *uy * sb; z = zb;
            int nl = *uz > 0 ? l + 1 : l - 1;
            if (nl < 0) return 1;                     /* at the top, going up */
            double c2, R = fresnel(t->n[l], t->n[nl], fabs(*uz), &c2);
            if (rnd(r) < R) *uz = -*uz;
            else { double k = t->n[l] / t->n[nl]; *ux *= k; *uy *= k; *uz = *uz > 0 ? c2 : -c2; l = nl; }
            continue;
        }
        x += *ux * s; y += *uy * s; z += *uz * s;
        *w -= *w * t->mua[l] / mut;
        double ca = hg_cos(rnd(r), t->g[l]), sa = sqrt(fmax(0.0, 1.0 - ca * ca));
        double ph = 6.283185307179586 * rnd(r), cp = cos(ph), sp = sin(ph), nx, ny, nz;
        if (fabs(*uz) > 0.99999) { nx = sa * cp; ny = sa * sp; nz = *uz > 0 ? ca : -ca; }
        else {
            double q = sqrt(1.0 - *uz * *uz);
            nx = sa * (*ux * *uz * cp - *uy * sp) / q + *ux * ca; ny = sa * (*uy * *uz * cp + *ux * sp) / q + *uy * ca;
            nz = -sa * cp * q + *uz * ca;
        }
        double nn = sqrt(nx * nx + ny * ny + nz * nz); *ux = nx / nn; *uy = ny / nn; *uz = nz / nn;
        if (*w < 1e-4) { if (rnd(r) < 0.1) *w *= 10.0; else return 0; }
    }
    return 0;
}

/* One photon. Returns its exit weight; *skin is 1 if it entered the skin before leaving. */
static double coated(const Stack *t, double ci0, Rng *r, double rough_s, double rough_c, double nc, int mode,
                     int *skin) {
    double ns = t->n[0];
    double ux = sqrt(fmax(0.0, 1.0 - ci0 * ci0)), uy = 0, uz = ci0, w = 1.0;
    *skin = 0;
    /* medium indices above the skin: air (mode 0) or air | coat */
    double above_skin = mode == 1 ? nc : 1.0;   /* what the skin interface sees on its upper side */
    int in_coat = 0;                            /* 0: air above everything; 1: inside the coat */
    if (mode != 0) {
        if (!iface(r, rough_c, 1.0, nc, &ux, &uy, &uz)) return 0;
        if (uz < 0) return w;                   /* coat highlight */
        in_coat = 1;
    }
    for (int bounce = 0; bounce < 10000; ++bounce) {
        /* going down onto the skin interface */
        if (!iface(r, rough_s, above_skin, ns, &ux, &uy, &uz)) return 0;
        if (uz > 0) {                           /* into the skin */
            *skin = 1;
            if (!skin_walk(t, r, &w, &ux, &uy, &uz)) return 0;
            for (int k = 0; k < 10000; ++k) {   /* leave the skin: up through its interface */
                if (!iface(r, rough_s, ns, above_skin, &ux, &uy, &uz)) return 0;
                if (uz < 0) break;
                if (!skin_walk(t, r, &w, &ux, &uy, &uz)) return 0;
            }
            if (uz > 0) return 0;
        }
        /* now going up, above the skin */
        if (!in_coat) return w;                 /* uncoated: out into the air */
        if (!iface(r, rough_c, nc, 1.0, &ux, &uy, &uz)) return 0;
        if (uz < 0) return w;                   /* out through the coat */
        /* reflected back down inside the coat: loop to the skin interface again */
    }
    return 0;
}

int main(void) {
    long n;
    uint64_t seed;
    double rough, mu, depth, ae, se, ad, sd, rc, nc;
    int mode;
    while (scanf("%ld %" SCNu64 " %lf %lf %lf %lf %lf %lf %lf %lf %lf %d", &n, &seed, &rough, &mu, &depth,
                 &ae, &se, &ad, &sd, &rc, &nc, &mode) == 12) {
        Stack t = {2, {ae, ad}, {se * 5, sd * 5}, {.8, .8}, {1.4, 1.38}, {0, depth, INFINITY}};
        double sk = 0, sq = 0, other = 0;
        #pragma omp parallel for reduction(+:sk,sq,other) schedule(static)
        for (long i = 0; i < n; ++i) {
            uint64_t state = seed * 0xd1342543de82ef95ULL + 2 * (uint64_t)i;
            Rng rng = {{splitmix(&state), splitmix(&state)}};
            int s;
            double w = coated(&t, mu, &rng, rough, rc, nc, mode, &s);
            if (!(w > 0)) continue;
            if (s) { sk += w; sq += w * w; } else other += w;
        }
        printf("%.12g %.12g %.12g\n", sk / n, sq / n, other / n);
        fflush(stdout);
    }
    return 0;
}
