/* LightBSDF side of the coat-factor comparison (scripts/coat_reference.py). Compile with
 *   cc -O2 -I<LightRT>/examples/mtlxrender mc/lb_coat_dump.c -o mc/lb_coat_dump -lm
 * Each input row: wavelength, melanin, eumelanin, epidermis (um), blood, oxygen, skin (specular)
 * roughness, view cosine, coat roughness, coat ior. Prints the hemispherical skin return (the cosine
 * lobe after the skin correction, lbs_lobe_cos) without a coat and under a full white coat. */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "lightbsdf_spectral.h"

static double skin_return(const LbsParams *p, float mu, float nm) {
    const float n3[3] = {nm, nm, nm};
    LbParams q;
    LbState s;
    lbs_lane_params(p, n3, &q);
    LbV wo = lb_v(sqrtf(fmaxf(0.0f, 1.0f - mu * mu)), 0.0f, mu);
    if (!lb_prepare(&q, wo, &s)) return 0.0;
    const int NU = 512, NP = 64;   /* the lobe is smooth; z = u^2 resolves the grazing strip */
    double sum = 0.0;
    for (int a = 0; a < NU; ++a)
        for (int b = 0; b < NP; ++b) {
            double u = (a + 0.5) / NU, z = u * u, dz = 2.0 * u / NU, ph = 2.0 * M_PI * (b + 0.5) / NP;
            double st = sqrt(1.0 - z * z);
            LbV wi = lb_v((float)(st * cos(ph)), (float)(st * sin(ph)), (float)z);
            sum += lbs_lobe_cos(p, 1, &s, wi, nm, 0) * dz * (2.0 * M_PI / NP);
        }
    return sum;
}

int main(void) {
    float nm, fm, eu, de, fb, sat, rs, mu, rc, nc;
    while (scanf("%f %f %f %f %f %f %f %f %f %f", &nm, &fm, &eu, &de, &fb, &sat, &rs, &mu, &rc, &nc) == 10) {
        LbsParams p;
        memset(&p, 0, sizeof p);
        p.subsurface_weight = 1; p.specular_weight = 1; p.specular_ior = 1.4f; p.specular_roughness = rs;
        sp_s8_flat(1.0f, p.transmission_color); sp_s8_flat(1.0f, p.coat_color);
        lbs_skin_defaults(&p.skin);
        p.skin.weight = 1; p.skin.melanin = fm; p.skin.eumelanin = eu; p.skin.epidermis = de;
        p.skin.blood = fb; p.skin.oxygen = sat;
        p.coat_roughness = rc; p.coat_ior = nc;
        p.coat_weight = 0;
        double bare = skin_return(&p, mu, nm);
        p.coat_weight = 1;
        double coat = skin_return(&p, mu, nm);
        printf("%.9g %.9g\n", bare, coat);
    }
    return 0;
}
