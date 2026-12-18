/* Flatland (2D) two-layer skin random walk following Aliaga, Hery, Xia, "Estimation of Spectral Biophysical
 * Skin Properties from Captured RGB Albedo" (CGF 41(2), 2022; arXiv:2201.10695), Sec. 3.2:
 *  - the walk is 2D, with the 2D Henyey-Greenstein phase function (d'Eon 2021);
 *  - it starts just inside the surface, direction Lambertian about the inward normal (no entry loss);
 *  - epidermis over a semi-infinite dermis, both n = 1.4, so the inner interface only changes mu_a, mu_s;
 *  - at the outer surface the packet leaves with the Fresnel transmittance 1.4 -> 1 and is otherwise
 *    reflected back (the paper does not state the exit rule; this is our reading).
 * stdin : mua_e musp_e mua_d musp_d d_e g_e g_d   (cm^-1 x4, cm, anisotropies), one case per line
 * argv  : packets [seed] [threads];   stdout: A A 0   (diffuse albedo, twice for the 3-column format)
 * Build: cc -O2 -fopenmp skin_mc2d.c -o skin_mc2d -lm   (-DNO_EXIT_FRESNEL: leave on first arrival)
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <omp.h>

typedef struct { uint64_t s[2]; } Rng;
static inline uint64_t rotl(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static inline uint64_t rnext(Rng *r) {
    uint64_t s0 = r->s[0], s1 = r->s[1], res = s0 + s1;
    s1 ^= s0; r->s[0] = rotl(s0, 55) ^ s1 ^ (s1 << 14); r->s[1] = rotl(s1, 36);
    return res;
}
static inline double rnd(Rng *r) { return ((rnext(r) >> 11) + 0.5) * (1.0 / 9007199254740992.0); }
static uint64_t splitmix(uint64_t *x) {
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL; z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static double fresnel_out(double ci) { /* n 1.4 -> 1.0, unpolarised */
    const double n1 = 1.4, n2 = 1.0;
    double st2 = n1 * n1 / (n2 * n2) * (1.0 - ci * ci);
    if (st2 >= 1.0) return 1.0;
    double c2 = sqrt(1.0 - st2);
    double rs = (n1 * ci - n2 * c2) / (n1 * ci + n2 * c2), rp = (n1 * c2 - n2 * ci) / (n1 * c2 + n2 * ci);
    return 0.5 * (rs * rs + rp * rp);
}
/* 2D Henyey-Greenstein: tan(theta/2) = (1-g)/(1+g) tan(pi (u - 1/2)) */
static double hg2d(double u, double g) { return 2.0 * atan((1.0 - g) / (1.0 + g) * tan(M_PI * (u - 0.5))); }

typedef struct { double mua[2], mus[2], g[2], d; } Tissue;

static double walk(const Tissue *t, Rng *r) {
    double s0 = 2.0 * rnd(r) - 1.0;               /* Lambertian in 2D: pdf cos(theta)/2 */
    double ux = s0, uz = sqrt(1.0 - s0 * s0), z = 0.0, w = 1.0;
    for (int it = 0; it < 1000000; ++it) {
        int L = z < t->d ? 0 : 1;
        double mut = t->mua[L] + t->mus[L], s = -log(rnd(r)) / mut;
        double zb = L == 0 ? (uz > 0 ? t->d : 0.0) : (uz < 0 ? t->d : INFINITY);
        if (uz != 0.0 && isfinite(zb) && (zb - z) / uz < s) {     /* reach a boundary first */
            z = zb;
            if (zb == 0.0) {                                       /* outer surface */
#ifdef NO_EXIT_FRESNEL
                return w;
#else
                if (rnd(r) >= fresnel_out(-uz)) return w;
                uz = -uz;
#endif
            } else z += uz > 0 ? 1e-12 : -1e-12;                   /* index-matched inner interface */
            continue;
        }
        z += uz * s;
        w *= t->mus[L] / mut;
        double th = hg2d(rnd(r), t->g[L]), c = cos(th), sn = sin(th);
        double nx = ux * c - uz * sn, nz = ux * sn + uz * c; ux = nx; uz = nz;
        if (w < 1e-4) { if (rnd(r) < 0.1) w *= 10.0; else return 0.0; }
    }
    return 0.0;
}

int main(int argc, char **argv) {
    long n = argc > 1 ? atol(argv[1]) : 100000;
    uint64_t seed = argc > 2 ? strtoull(argv[2], 0, 10) : 1;
    int thr = argc > 3 ? atoi(argv[3]) : 1;
    omp_set_num_threads(thr < 1 ? 1 : thr);
    Tissue t; double mp[4], gg[2]; int ci = 0;
    while (scanf("%lf %lf %lf %lf %lf %lf %lf", &mp[0], &mp[1], &mp[2], &mp[3], &t.d, &gg[0], &gg[1]) == 7) {
        for (int l = 0; l < 2; ++l) { t.mua[l] = mp[2 * l]; t.g[l] = gg[l]; t.mus[l] = mp[2 * l + 1] / (1.0 - gg[l]); }
        double A = 0;
        #pragma omp parallel reduction(+:A)
        {
            uint64_t sd = seed * 1000003ULL + ci * 7919ULL + omp_get_thread_num();
            Rng r = { { splitmix(&sd), splitmix(&sd) } };
            #pragma omp for schedule(static)
            for (long k = 0; k < n; ++k) A += walk(&t, &r);
        }
        printf("%.6f %.6f 0\n", A / n, A / n); fflush(stdout); ++ci;
    }
    return 0;
}
