/* Two-layer skin Monte Carlo (epidermis over a semi-infinite dermis).
 *
 * stdin : one case per line: mua_e musp_e mua_d musp_d d_e g_e g_d   (cm^-1 x4, cm, anisotropies)
 * argv  : photons per case [seed] [threads]
 * stdout: R_normal R_lambert rbar_normal [cm]   (diffuse reflectance incl. specular excluded)
 *
 * Reduced scattering is converted per layer: mus = musp / (1 - g). Henyey-Greenstein phase,
 * Fresnel at air/epidermis (n 1.0/1.40) and epidermis/dermis (1.40/1.38), weight absorption,
 * Russian roulette below 1e-4. R excludes the front-surface (specular) reflection: it is the
 * light that entered the tissue and came back out, which is what a Lambert-like subsurface
 * lobe stands for (the specular lobe has its own Fresnel term in LightBSDF).
 * Build: cc [-DN_DER=1.40] -O2 -fopenmp skin_mc.c -o skin_mc -lm
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <omp.h>

#define G_HG 0.8
#define N_AIR 1.0
#define N_EPI 1.40
#ifndef N_DER
#define N_DER 1.38
#endif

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

/* unpolarised Fresnel reflectance, cos of incidence ci in medium n1 -> n2; returns cos of the
 * transmitted angle in *ct (0 if total reflection) */
static double fresnel(double n1, double n2, double ci, double *ct) {
    double st2 = n1 * n1 / (n2 * n2) * (1.0 - ci * ci);
    if (st2 >= 1.0) { *ct = 0.0; return 1.0; }
    double c2 = sqrt(1.0 - st2); *ct = c2;
    double rs = (n1 * ci - n2 * c2) / (n1 * ci + n2 * c2);
    double rp = (n1 * c2 - n2 * ci) / (n1 * c2 + n2 * ci);
    return 0.5 * (rs * rs + rp * rp);
}

static double hg_cos(double u, double g) {
    if (fabs(g) < 1e-6) return 2.0 * u - 1.0;
    double t = (1.0 - g * g) / (1.0 - g + 2.0 * g * u);
    double c = (1.0 + g * g - t * t) / (2.0 * g);
    return c > 1.0 ? 1.0 : (c < -1.0 ? -1.0 : c);
}

typedef struct { double mua[2], mus[2], g[2], d; } Tissue;

/* one packet; ci0 = cos of the incidence angle in air; returns exit weight, radius in *rad */
static double packet(const Tissue *t, double ci0, Rng *r, double *rad) {
    double ct;
    double fr = fresnel(N_AIR, N_EPI, ci0, &ct);
    double w = 1.0 - fr;
    double x = 0, y = 0, z = 0;
    /* direction in the tissue: Snell refraction */
    double sin0 = sqrt(fmax(0.0, 1.0 - ci0 * ci0)), sint = N_AIR / N_EPI * sin0;
    double ux = sint, uy = 0, uz = ct;
    int L = 0;
    *rad = 0;
    for (int it = 0; it < 200000; ++it) {
        double mut = t->mua[L] + t->mus[L];
        double s = -log(rnd(r)) / mut;
        /* boundary of the current layer along z */
        if (L == 0) {
            double zb = uz > 0 ? t->d : 0.0;
            if (uz != 0 && (zb - z) / uz < s) {
                double sb = (zb - z) / uz;
                x += ux * sb; y += uy * sb; z = zb;
                if (uz > 0) { /* epidermis -> dermis */
                    double c2; double R = fresnel(N_EPI, N_DER, uz, &c2);
                    if (rnd(r) < R) { uz = -uz; }
                    else { double k = N_EPI / N_DER; ux *= k; uy *= k; uz = c2; L = 1; }
                } else { /* epidermis -> air */
                    double c2; double R = fresnel(N_EPI, N_AIR, -uz, &c2);
                    if (rnd(r) < R) { uz = -uz; }
                    else { *rad = sqrt(x * x + y * y); return w; }
                }
                w *= 1.0; continue;
            }
        } else {
            if (uz < 0 && (0.0 - (z - t->d)) / uz < s) { /* dermis -> epidermis */
                double sb = (t->d - z) / uz;
                x += ux * sb; y += uy * sb; z = t->d;
                double c2; double R = fresnel(N_DER, N_EPI, -uz, &c2);
                if (rnd(r) < R) { uz = -uz; }
                else { double k = N_DER / N_EPI; ux *= k; uy *= k; uz = -c2; L = 0; }
                continue;
            }
        }
        x += ux * s; y += uy * s; z += uz * s;
        double dw = w * t->mua[L] / mut; w -= dw;
        /* scatter */
        double ca = hg_cos(rnd(r), t->g[L]), sa = sqrt(fmax(0.0, 1.0 - ca * ca));
        double ph = 6.283185307179586 * rnd(r), cp = cos(ph), sp = sin(ph);
        double nx, ny, nz;
        if (fabs(uz) > 0.99999) { nx = sa * cp; ny = sa * sp; nz = uz > 0 ? ca : -ca; }
        else {
            double q = sqrt(1.0 - uz * uz);
            nx = sa * (ux * uz * cp - uy * sp) / q + ux * ca;
            ny = sa * (uy * uz * cp + ux * sp) / q + uy * ca;
            nz = -sa * cp * q + uz * ca;
        }
        double nn = sqrt(nx * nx + ny * ny + nz * nz); ux = nx / nn; uy = ny / nn; uz = nz / nn;
        if (w < 1e-4) { if (rnd(r) < 0.1) w *= 10.0; else return 0.0; }
    }
    return 0.0;
}

int main(int argc, char **argv) {
    long n = argc > 1 ? atol(argv[1]) : 100000;
    uint64_t seed = argc > 2 ? strtoull(argv[2], 0, 10) : 1;
    int thr = argc > 3 ? atoi(argv[3]) : omp_get_max_threads() / 2;
    if (thr < 1) thr = 1;
    omp_set_num_threads(thr);
    Tissue t; double mp[4], gg[2];
    int ci = 0;
    while (scanf("%lf %lf %lf %lf %lf %lf %lf", &mp[0], &mp[1], &mp[2], &mp[3], &t.d, &gg[0], &gg[1]) == 7) {
        for (int l = 0; l < 2; ++l) { t.mua[l] = mp[2 * l]; t.g[l] = gg[l]; t.mus[l] = mp[2 * l + 1] / (1.0 - gg[l]); }
        double Rn = 0, Rl = 0, rb = 0;
        #pragma omp parallel reduction(+:Rn,Rl,rb)
        {
            int id = omp_get_thread_num();
            uint64_t sd = seed * 1000003ULL + ci * 7919ULL + id;
            Rng r = { { splitmix(&sd), splitmix(&sd) } };
            double rad;
            #pragma omp for schedule(static)
            for (long k = 0; k < n; ++k) {
                double w = packet(&t, 1.0, &r, &rad); Rn += w; rb += w * rad;
                double c = sqrt(rnd(&r)); /* cosine-weighted incidence */
                Rl += packet(&t, c, &r, &rad);
            }
        }
        printf("%.6f %.6f %.6f\n", Rn / n, Rl / n, Rn > 0 ? rb / Rn : 0.0);
        fflush(stdout); ++ci;
    }
    return 0;
}
