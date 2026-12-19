/* Pure skin BRDF divided by its normal value, with the specular BRDF removed.
 * Compile with the mtlxrender directory on the include path. */
#include <stdio.h>
#include "lightbsdf_spectral.h"

static float skin(const LbsParams *p, float co, float ci) {
    const float nm[3] = {450, 550, 650};
    LbV wo = lb_v(sqrtf(1-co*co), 0, co), wi = lb_v(0, sqrtf(1-ci*ci), ci);
    float result[3], all[3], diffuse[3];
    LbParams q;
    LbState s;
    lbs_eval(p, wo, wi, nm, result);
    lbs_lane_params(p, nm, &q);
    lb_prepare(&q, wo, &s);
    lb_eval_terms_mode(&s, wi, all, diffuse, 1, 1);
    return (result[1] - (all[1] - diffuse[1])) / ci;
}

int main(void) {
    LbsParams p = {0};
    p.subsurface_weight = p.specular_weight = 1;
    p.specular_ior = 1.4f;
    p.coat_ior = 1.6f;
    lbs_skin_defaults(&p.skin);
    p.skin.weight = 1;
    p.skin.melanin = .10f;
    p.skin.epidermis = 60;
    puts("roughness angle throughput factor tilted_view tilted_light");
    for (int k = 2; k <= 8; k += 2) {
        p.specular_roughness = k * .1f;
        LbParams q;
        const float nm[3] = {450, 550, 650};
        lbs_lane_params(&p, nm, &q);
        float normal = skin(&p, 1, 1);
        for (int a = 70; a <= 85; a += 15) {
            float mu = cosf(a * 3.14159265f / 180);
            float t = lb_weights(&q, mu).spec_through / lb_weights(&q, 1).spec_through;
            float tau, v;
            lbs_skin_tv(&p.skin, nm[1], &tau, &v);
            float rho = lbs_skin_albedo(&p.skin, nm[1]);
            float peak2 = lbs_skin_profile(tau,v,rho,p.specular_roughness,1,1);
            float f = lbs_skin_profile(tau,v,rho,p.specular_roughness,mu,1) / peak2;
            float expected = fminf(f, fminf(t, 1) / (rho * peak2));
            float view = skin(&p, mu, 1) / normal, light = skin(&p, 1, mu) / normal;
            printf("%.1f %d %.6f %.6f %.6f %.6f\n", p.specular_roughness, a, t, f, view, light);
            if (!(fabsf(view - expected) < 1e-5f && fabsf(light - expected) < 1e-5f)) return 1;
        }
    }
    return 0;
}
