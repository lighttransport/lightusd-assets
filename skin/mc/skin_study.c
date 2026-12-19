/* Directional and spatial validation. Compile with -I<LightRT>/examples/mtlxrender.
 * Each input row: photon count, seed, roughness (0 = smooth), cosine,
 * epidermal depth (cm), absorption and reduced scattering of each layer.
 * Negative cosine encodes an equal-mu bin for reciprocal bin tests. */
#define SKIN_STUDY
#include <inttypes.h>
#include "skin_mcn.c"
#define NR 14
#define NB 8
int main(void) {
    long n;
    uint64_t seed;
    double rough, mu, depth, ae, se, ad, sd;
    while (scanf("%ld %" SCNu64 " %lf %lf %lf %lf %lf %lf %lf", &n, &seed,
                 &rough, &mu, &depth, &ae, &se, &ad, &sd) == 9) {
        Stack t = {2, {ae, ad}, {se*5, sd*5}, {.8,.8}, {1.4,1.38}, {0,depth,INFINITY}};
        double sum=0, moment=0, sq=0, hist[NR]={0}, bins[NB]={0};
        long capped=0;
        #pragma omp parallel for reduction(+:sum,moment,sq,capped,hist[:NR],bins[:NB]) schedule(static)
        for (long i=0; i<n; ++i) {
            uint64_t state = seed * 0xd1342543de82ef95ULL + 2*(uint64_t)i;
            Rng rng = {{splitmix(&state),splitmix(&state)}};
            Boundary b = {rough,0,0};
            double r=0, ci=mu;
            if (mu < 0) {
                int k = (int)(-mu)-1;
                ci = sqrt(k*k+(2*k+1)*rnd(&rng))/NB;
            }
            double w=packet(&t,ci,&rng,&r,&b);
            capped += b.capped;
            if (!(w>0)) continue;
            sum+=w; sq+=w*w; moment+=w*r;
            for(int k=0;k<NR;k++) if (r<=ldexp(.00025,k)) hist[k]+=w;
            int j=(int)(b.exit_cos*NB);
            bins[j<NB?j:NB-1]+=w;
        }
        printf("%.12g %.12g %.12g %ld",sum/n,sq/n,sum?moment/sum:0,capped);
        for(int k=0;k<NR;k++) printf(" %.9g",sum?hist[k]/sum:0);
        for(int k=0;k<NB;k++) printf(" %.9g",bins[k]/n);
        puts("");
    }
}
