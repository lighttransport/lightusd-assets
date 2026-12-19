/* Integrate the actual spectral eval over outgoing directions. Remove the
 * highlight explicitly. Skin here is isotropic with no azimuth dependence. */
#include <stdio.h>
#include "lightbsdf_spectral.h"

int main(void) {
    float nm, fm, eu, de, fb, sat, rough, angle;
    while (scanf("%f %f %f %f %f %f %f %f", &nm,&fm,&eu,&de,&fb,&sat,&rough,&angle)==8) {
        LbsParams p = {0};
        p.skin.weight = p.subsurface_weight = p.specular_weight = 1;
        p.specular_ior = 1.4f;
        p.coat_ior = 1.6f;
        p.specular_roughness = rough;
        p.skin.melanin = fm; p.skin.eumelanin = eu; p.skin.epidermis = de * 1e4f;
        p.skin.blood = fb; p.skin.oxygen = sat;
        float mu = cosf(angle * LB_PI / 180), wl[3] = {nm,nm,nm};
        LbV v = lb_v(sqrtf(fmaxf(0,1-mu*mu)),0,mu);
        LbParams q;
        lbs_lane_params(&p,wl,&q);
        double forward=0, reverse=0;
        for(int k=0;k<256;k++) {
            float z=(k+.5f)/256;
            LbV l = lb_v(0,sqrtf(1-z*z),z);
            for(int j=0;j<2;j++) {
                LbV wo=j?v:l, wi=j?l:v;
                LbState s;
                float a[3], all[3], diffuse[3];
                if(!lb_prepare(&q,wo,&s)) return 1;
                lbs_eval(&p,wo,wi,wl,a);
                lb_eval_terms_mode(&s,wi,all,diffuse,1,1);
                double f=(a[0]-(all[0]-diffuse[0]))/wi.z;
                if(j) reverse+=2*LB_PI*z*f/256;
                else forward+=2*LB_PI*z*f/256;
            }
        }
        printf("%.10g %.10g %.10g\n",forward,reverse,lbs_skin_radius_rough_mm(&p.skin,nm,rough));
    }
    return 0;
}
