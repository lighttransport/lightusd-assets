/* Hair fiber Monte Carlo: an infinite circular cylinder of radius 1 (lengths in fiber radii, as Chiang's
 * sigma_a), cortex index 1.55, a concentric medulla of radius m.
 *
 * stdin : one case per line: sa_c sa_m mus_m m mus_c g theta_i_deg
 *         sa_c   cortex absorption (melanin, dye) [1/radius]
 *         sa_m   medulla absorption
 *         mus_m  medulla scattering (air-filled cells)
 *         m      medulla radius fraction, [0, 1)
 *         mus_c  cortex scattering (air voids of grey hair, 0 for pigmented hair)
 *         g      Henyey-Greenstein anisotropy of both scatterers
 *         theta_i_deg  inclination of the incident light from the normal plane
 * argv  : photons per case [seed] [threads] [cuticle tilt alpha in degrees] [aspect b]
 *         aspect b <= 1: elliptical cross-section with semi-axes 1 and b (medulla scaled alike), the fiber's
 *         rotation about its axis uniform per photon, entry offset uniform over the projected width.
 *         With a tilt, the surface normal is the radial normal rotated by alpha toward +z (the cuticle scales'
 *         facets) at every surface event, and each line ends with 4 more numbers: the energy-weighted mean of
 *         theta_o + theta_i in degrees for R, TT, TRT, TRRT (the longitudinal shift of each lobe's cone).
 * stdout: per case  E_R E_TT E_TRT E_TRRT E_S  vS  hS[0..35]
 *         E_*: energy fraction leaving by lobe order without a volume scattering event (R: reflected at entry,
 *         TT: out at the first internal hit, TRT: after one internal reflection, TRRT: after two or more)
 *         and with at least one (S); vS: mean of (sin theta_o + sin theta_i)^2 over the S light (its
 *         longitudinal spread about the specular cone); hS: histogram of the S light over the azimuth
 *         phi_o - phi_i in 36 bins from -pi (energy fractions, sum E_S).
 * Fresnel (unpolarised) decides reflection or refraction at the surface; interactions inside are analog
 * (absorb with probability mu_a / mu_t, else scatter). Photons enter at offset h uniform in [-1, 1].
 * Build: cc -O2 -fopenmp fiber_mc.c -o fiber_mc -lm */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <omp.h>

#define ETA 1.55
#define NB 36

static inline double rnd(uint64_t *s) { *s = *s * 6364136223846793005ULL + 1442695040888963407ULL; return ((*s >> 11) + 0.5) * (1.0 / 9007199254740992.0); }

static double fresnel(double ci, double eta) { /* ci = cos incidence > 0, eta = n_t / n_i */
    double s2 = (1 - ci * ci) / (eta * eta);
    if (s2 >= 1) return 1;
    double ct = sqrt(1 - s2), rs = (ci - eta * ct) / (ci + eta * ct), rp = (eta * ci - ct) / (eta * ci + ct);
    return 0.5 * (rs * rs + rp * rp);
}

static double ASP = 1.0;   /* cross-section aspect: x^2 + (y / ASP)^2 = r^2 */
static inline double erad(const double p[3]) { return sqrt(p[0] * p[0] + p[1] * p[1] / (ASP * ASP)); }

/* distance along d from p to the ellipse x^2 + (y/ASP)^2 = r^2 (exit side when inside, entry when outside), or -1 */
static double hit_circle(const double p[3], const double d[3], double r, int inside) {
    double k = 1.0 / (ASP * ASP);
    double a = d[0] * d[0] + d[1] * d[1] * k;
    if (a < 1e-18) return -1;
    double b = p[0] * d[0] + p[1] * d[1] * k, c = p[0] * p[0] + p[1] * p[1] * k - r * r, disc = b * b - a * c;
    if (disc < 0) return -1;
    double q = sqrt(disc);
    double t = inside ? (-b + q) / a : (-b - q) / a;
    return t > 1e-12 ? t : -1;
}

static void hg(double d[3], double g, uint64_t *s) {
    double ct;
    if (fabs(g) < 1e-6) ct = 2 * rnd(s) - 1;
    else { double f = (1 - g * g) / (1 - g + 2 * g * rnd(s)); ct = (1 + g * g - f * f) / (2 * g); }
    ct = fmax(-1, fmin(1, ct));
    double st = sqrt(1 - ct * ct), ph = 2 * M_PI * rnd(s), cp = cos(ph), sp = sin(ph);
    double u[3], v[3];
    if (fabs(d[2]) < 0.9) { u[0] = d[1]; u[1] = -d[0]; u[2] = 0; } else { u[0] = 0; u[1] = d[2]; u[2] = -d[1]; }
    double l = sqrt(u[0] * u[0] + u[1] * u[1] + u[2] * u[2]);
    for (int i = 0; i < 3; ++i) u[i] /= l;
    v[0] = d[1] * u[2] - d[2] * u[1]; v[1] = d[2] * u[0] - d[0] * u[2]; v[2] = d[0] * u[1] - d[1] * u[0];
    for (int i = 0; i < 3; ++i) d[i] = st * (cp * u[i] + sp * v[i]) + ct * d[i];
}

/* refract d through the surface with unit normal n pointing toward the incident side; eta = n_t / n_i */
static void refract(double d[3], const double n[3], double eta) {
    double ci = -(d[0] * n[0] + d[1] * n[1] + d[2] * n[2]), k = 1 / eta;
    double ct = sqrt(fmax(0, 1 - k * k * (1 - ci * ci)));
    for (int i = 0; i < 3; ++i) d[i] = k * d[i] + (k * ci - ct) * n[i];
}

int main(int argc, char **argv) {
    long N = argc > 1 ? atol(argv[1]) : 100000;
    uint64_t seed = argc > 2 ? strtoull(argv[2], 0, 10) : 1;
    int thr = argc > 3 ? atoi(argv[3]) : omp_get_max_threads() / 2;
    const int tilted = argc > 4;
    const double al = tilted ? atof(argv[4]) * M_PI / 180 : 0.0, ca = cos(al), sa = sin(al);
    ASP = argc > 5 ? atof(argv[5]) : 1.0;
    omp_set_num_threads(thr > 0 ? thr : 1);
    double sac, sam, musm, m, musc, g, thd;
    long cs = 0;
    while (scanf("%lf %lf %lf %lf %lf %lf %lf", &sac, &sam, &musm, &m, &musc, &g, &thd) == 7) {
        double th = thd * M_PI / 180, sti = sin(th), cti = cos(th);
        double E[5] = {0}, vS = 0, hS[NB] = {0}, Sh[4] = {0};
        ++cs;
        #pragma omp parallel
        {
            double El[5] = {0}, vl = 0, hl[NB] = {0}, Shl[4] = {0};
            uint64_t s = seed * 0x9E3779B97F4A7C15ULL + (uint64_t)cs * 1000003ULL + (uint64_t)omp_get_thread_num() * 7919ULL;
            #pragma omp for
            for (long k = 0; k < N; ++k) {
                double h = 2 * rnd(&s) - 1;
                double p[3], d[3], psi = 0.0;
                if (ASP == 1.0) { p[0] = sqrt(1 - h * h); p[1] = h; p[2] = 0; d[0] = -cti; d[1] = 0; d[2] = sti; }
                else {   /* light along -u, u = (cos psi, sin psi): the fiber turned by -psi */
                    psi = 2 * M_PI * rnd(&s);
                    double ux = cos(psi), uy = sin(psi), vx = -uy, vy = ux, w = sqrt(vx * vx + ASP * ASP * vy * vy);
                    double q[3] = {4 * ux + h * w * vx, 4 * uy + h * w * vy, 0};
                    d[0] = -cti * ux; d[1] = -cti * uy; d[2] = sti;
                    double t0 = hit_circle(q, d, 1.0, 0);
                    if (t0 < 0) continue;
                    for (int i = 0; i < 3; ++i) p[i] = q[i] + t0 * d[i];
                    p[2] = 0;
                }
                double nr[3] = {p[0], p[1] / (ASP * ASP), 0}, nl = sqrt(nr[0] * nr[0] + nr[1] * nr[1]);
                double n[3] = {ca * nr[0] / nl, ca * nr[1] / nl, sa};   /* outward, tilted by the cuticle */
                double ci = -(d[0] * n[0] + d[1] * n[1] + d[2] * n[2]);
                if (ci <= 0) continue;   /* the tilted facet faces away from the light: not counted */
                int lobe;
                if (rnd(&s) < fresnel(ci, ETA)) {                      /* R */
                    double dn = d[0] * n[0] + d[1] * n[1] + d[2] * n[2];
                    for (int i = 0; i < 3; ++i) d[i] -= 2 * dn * n[i];
                    lobe = 0;
                } else {
                    refract(d, n, ETA);
                    int refl = 0, scat = 0, alive = 1;
                    for (int it = 0; it < 100000 && alive; ++it) {
                        double r2 = erad(p); r2 *= r2;
                        int inmed = m > 0 && r2 < m * m;   /* the boundary step below puts p clearly on one side */
                        double mua = inmed ? sam : sac, mus = inmed ? musm : musc, mut = mua + mus;
                        /* distance to the next boundary of the current region */
                        double tb;
                        if (inmed) tb = hit_circle(p, d, m, 1);
                        else {
                            double tm = m > 0 ? hit_circle(p, d, m, 0) : -1, to = hit_circle(p, d, 1.0, 1);
                            tb = (tm > 0 && (to < 0 || tm < to)) ? tm : to;
                        }
                        double tf = mut > 0 ? -log(rnd(&s)) / mut : 1e30;
                        if (tb > 0 && tb <= tf) {
                            for (int i = 0; i < 3; ++i) p[i] += tb * d[i];
                            double rr = erad(p);
                            if (fabs(rr - 1) < 1e-9) {                    /* outer surface, from inside */
                                double gx = p[0], gy = p[1] / (ASP * ASP), gl = sqrt(gx * gx + gy * gy);
                                double nn[3] = {-ca * gx / gl, -ca * gy / gl, -sa};   /* toward the inside */
                                double c = -(d[0] * nn[0] + d[1] * nn[1] + d[2] * nn[2]);
                                if (c <= 0) { nn[0] = -gx / gl; nn[1] = -gy / gl; nn[2] = 0; c = -(d[0] * nn[0] + d[1] * nn[1]); }
                                if (rnd(&s) < fresnel(c, 1 / ETA)) {
                                    double dn = d[0] * nn[0] + d[1] * nn[1] + d[2] * nn[2];
                                    for (int i = 0; i < 3; ++i) d[i] -= 2 * dn * nn[i];
                                    ++refl;
                                } else { refract(d, nn, 1 / ETA); alive = 0; }
                                for (int i = 0; i < 2; ++i) p[i] *= (1 - 1e-12);
                            } else {                                         /* medulla boundary: no index step */
                                double sc = inmed ? (1 + 1e-9) : (1 - 1e-9);
                                for (int i = 0; i < 2; ++i) p[i] *= sc;
                            }
                        } else if (tb > 0 || mut > 0) {
                            for (int i = 0; i < 3; ++i) p[i] += tf * d[i];
                            if (rnd(&s) < mua / mut) { alive = -1; break; }
                            hg(d, g, &s); scat = 1;
                        } else { alive = -1; break; }
                    }
                    if (alive != 0) continue;                                  /* absorbed (or stuck) */
                    lobe = scat ? 4 : (refl == 0 ? 1 : refl == 1 ? 2 : 3);
                }
                El[lobe] += 1;
                if (lobe < 4) Shl[lobe] += (asin(fmax(-1.0, fmin(1.0, d[2]))) + th) * 180 / M_PI;
                if (lobe == 4) {
                    double so = d[2], dl = so + sti;   /* specular cone: sin theta_o = -sin theta_i */
                    vl += dl * dl;
                    double ph = atan2(d[1], d[0]) - psi;   /* light came from +u: phi_i = psi */
                    ph = fmod(ph + 3 * M_PI, 2 * M_PI) - M_PI;
                    int b = (int)((ph + M_PI) / (2 * M_PI) * NB); if (b < 0) b = 0; if (b >= NB) b = NB - 1;
                    hl[b] += 1;
                }
            }
            #pragma omp critical
            { for (int i = 0; i < 5; ++i) E[i] += El[i]; for (int i = 0; i < 4; ++i) Sh[i] += Shl[i]; vS += vl; for (int b = 0; b < NB; ++b) hS[b] += hl[b]; }
        }
        printf("%.6f %.6f %.6f %.6f %.6f %.6f", E[0] / N, E[1] / N, E[2] / N, E[3] / N, E[4] / N, E[4] > 0 ? vS / E[4] : 0.0);
        for (int b = 0; b < NB; ++b) printf(" %.6f", hS[b] / N);
        if (tilted) for (int i = 0; i < 4; ++i) printf(" %.4f", E[i] > 0 ? Sh[i] / E[i] : 0.0);
        printf("\n");
        fflush(stdout);
    }
    return 0;
}
