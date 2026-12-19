/* Multi-layer skin Monte Carlo (up to 6 layers, the last semi-infinite).
 *
 * stdin : one case per line:  L  then per layer  mua musp g n d   (cm^-1, cm^-1, -, index, cm; last d ignored)
 * argv  : photons per case [seed] [threads] [cos of incidence for the first column, default 1]
 * stdout: R_normal R_lambert rbar_normal [cm]   (front specular excluded, as in skin_mc.c)
 * Same physics as skin_mc.c (HG phase, Fresnel at every interface, weight absorption, Russian roulette),
 * generalised to any stack; with two layers and n 1.40/1.38 it reproduces skin_mc.c statistically.
 * Build: cc -O2 -fopenmp skin_mcn.c -o skin_mcn -lm */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <omp.h>
#define MAXL 6
typedef struct { uint64_t s[2]; } Rng;
static inline uint64_t rotl(uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
static inline uint64_t rnext(Rng *r) {
    uint64_t s0 = r->s[0], s1 = r->s[1], res = s0 + s1;
    s1 ^= s0; r->s[0] = rotl(s0, 55) ^ s1 ^ (s1 << 14); r->s[1] = rotl(s1, 36); return res;
}
static inline double rnd(Rng *r) { return ((rnext(r) >> 11) + 0.5) * (1.0 / 9007199254740992.0); }
static uint64_t splitmix(uint64_t *x) {
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL; z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL; return z ^ (z >> 31);
}
static double fresnel(double n1, double n2, double ci, double *ct) {
    double st2 = n1 * n1 / (n2 * n2) * (1.0 - ci * ci);
    if (st2 >= 1.0) { *ct = 0.0; return 1.0; }
    double c2 = sqrt(1.0 - st2); *ct = c2;
    double rs = (n1 * ci - n2 * c2) / (n1 * ci + n2 * c2), rp = (n1 * c2 - n2 * ci) / (n1 * c2 + n2 * ci);
    return 0.5 * (rs * rs + rp * rp);
}
static double hg_cos(double u, double g) {
    if (fabs(g) < 1e-6) return 2.0 * u - 1.0;
    double t = (1.0 - g * g) / (1.0 - g + 2.0 * g * u), c = (1.0 + g * g - t * t) / (2.0 * g);
    return c > 1.0 ? 1.0 : (c < -1.0 ? -1.0 : c);
}
typedef struct { int L; double mua[MAXL], mus[MAXL], g[MAXL], n[MAXL], z0[MAXL + 1]; } Stack;

#ifdef SKIN_STUDY
#include "lightbsdf.h"
/* GGX Smith microsurface at the air boundary only. Propagation in the tissue
 * uses +z inward. Transform into the starting side's frame for each walk. */
typedef struct { double rough, exit_cos; int capped; } Boundary;
static int boundary(Boundary *b, Rng *r, double eta, int entry, double *x, double *y, double *z) {
    uint32_t seed = (uint32_t)rnext(r);
    LbWalk w;
    LbV v = lb_normalize(lb_v(-*x, -*y, fabs(*z)));
    if (!lb_walk(lb_alpha(b->rough), eta, v, &seed, &w)) { ++b->capped; return 0; }
    *x = w.wi.x; *y = w.wi.y; *z = entry ? -w.wi.z : w.wi.z;
    return 1;
}
#define BOUNDARY_ARG , Boundary *b
#else
#define BOUNDARY_ARG
#endif
static double packet(const Stack *t, double ci0, Rng *r, double *rad BOUNDARY_ARG) {
    double ct, w = 1.0 - fresnel(1.0, t->n[0], ci0, &ct);
    double x = 0, y = 0, z = 0, sint = sqrt(fmax(0.0, 1.0 - ci0 * ci0)) / t->n[0];
    double ux = sint, uy = 0, uz = ct; int l = 0; *rad = 0;
#ifdef SKIN_STUDY
    if (b->rough > 0) {
        ux = sqrt(fmax(0., 1-ci0*ci0)); uz = ci0; w = 1;
        if (!boundary(b, r, 1/t->n[0], 1, &ux, &uy, &uz) || uz <= 0) return 0;
    }
#endif
    for (int it = 0; it < 400000; ++it) {
        double mut = t->mua[l] + t->mus[l], s = -log(rnd(r)) / mut;
        double zb = uz > 0 ? t->z0[l + 1] : t->z0[l];
        if (uz != 0 && isfinite(zb) && (zb - z) / uz < s) {
            double sb = (zb - z) / uz; x += ux * sb; y += uy * sb; z = zb;
            int nl = uz > 0 ? l + 1 : l - 1;
#ifdef SKIN_STUDY
            if (nl < 0 && b->rough > 0) {
                if (!boundary(b, r, t->n[0], 0, &ux, &uy, &uz)) return 0;
                if (uz < 0) { *rad = hypot(x,y); b->exit_cos = -uz; return w; }
                continue;
            }
#endif
            double n2 = nl < 0 ? 1.0 : t->n[nl], c2, R = fresnel(t->n[l], n2, fabs(uz), &c2);
            if (rnd(r) < R) uz = -uz;
            else if (nl < 0) {
#ifdef SKIN_STUDY
                b->exit_cos = c2;
#endif
                *rad = sqrt(x * x + y * y); return w; }
            else { double k = t->n[l] / n2; ux *= k; uy *= k; uz = uz > 0 ? c2 : -c2; l = nl; }
            continue;
        }
        x += ux * s; y += uy * s; z += uz * s;
        w -= w * t->mua[l] / mut;
        double ca = hg_cos(rnd(r), t->g[l]), sa = sqrt(fmax(0.0, 1.0 - ca * ca));
        double ph = 6.283185307179586 * rnd(r), cp = cos(ph), sp = sin(ph), nx, ny, nz;
        if (fabs(uz) > 0.99999) { nx = sa * cp; ny = sa * sp; nz = uz > 0 ? ca : -ca; }
        else {
            double q = sqrt(1.0 - uz * uz);
            nx = sa * (ux * uz * cp - uy * sp) / q + ux * ca; ny = sa * (uy * uz * cp + ux * sp) / q + uy * ca;
            nz = -sa * cp * q + uz * ca;
        }
        double nn = sqrt(nx * nx + ny * ny + nz * nz); ux = nx / nn; uy = ny / nn; uz = nz / nn;
        if (w < 1e-4) { if (rnd(r) < 0.1) w *= 10.0; else return 0.0; }
    }
    return 0.0;
}
#ifndef SKIN_STUDY
int main(int argc, char **argv) {
    long n = argc > 1 ? atol(argv[1]) : 100000;
    uint64_t seed = argc > 2 ? strtoull(argv[2], 0, 10) : 1;
    int thr = argc > 3 ? atoi(argv[3]) : omp_get_max_threads() / 2; if (thr < 1) thr = 1;
    omp_set_num_threads(thr);
    double cin = argc > 4 ? atof(argv[4]) : 1.0;
    Stack t; int ci = 0;
    while (scanf("%d", &t.L) == 1) {
        if (t.L < 1 || t.L > MAXL) { fprintf(stderr, "bad layer count\n"); return 1; }
        t.z0[0] = 0;
        for (int l = 0; l < t.L; ++l) {
            double mua, musp, g, nn, d;
            if (scanf("%lf %lf %lf %lf %lf", &mua, &musp, &g, &nn, &d) != 5) return 1;
            t.mua[l] = mua; t.g[l] = g; t.mus[l] = musp / (1.0 - g); t.n[l] = nn;
            t.z0[l + 1] = l == t.L - 1 ? INFINITY : t.z0[l] + d;
        }
        double Rn = 0, Rl = 0, rb = 0;
        #pragma omp parallel reduction(+:Rn,Rl,rb)
        {
            uint64_t sd = seed * 1000003ULL + ci * 7919ULL + omp_get_thread_num();
            Rng r = { { splitmix(&sd), splitmix(&sd) } }; double rad;
            #pragma omp for schedule(static)
            for (long k = 0; k < n; ++k) {
                double w = packet(&t, cin, &r, &rad); Rn += w; rb += w * rad;
                Rl += packet(&t, sqrt(rnd(&r)), &r, &rad);
            }
        }
        printf("%.6f %.6f %.6f\n", Rn / n, Rl / n, Rn > 0 ? rb / Rn : 0.0); fflush(stdout); ++ci;
    }
    return 0;
}

#endif
