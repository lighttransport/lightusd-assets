# LightHairBSDF closed form against the fiber MC

768 cases, 200000 photons each (sa_c 0-3, medulla m 0-0.5 with mus_m 0-100, cortex voids 0-10 in half the cases, g 0-0.8, inclination 0-70 degrees).

## Unscattered lobes (exact chord extinction, no fit)

| lobe | RMS | max abs |
|---|---|---|
| R | 0.0007 | 0.0024 |
| TT | 0.0006 | 0.0030 |
| TRT | 0.0002 | 0.0010 |
| TRRT+ | 0.0001 | 0.0006 |

## Scattered lobe

A_S = rho_m Im + rho_c Ic with Pade(x) = 1 / (1 + x + x^2/2 + x^3/6) (rational, in (0, 1]): rho_m = Pade(a1 sa_c (1 - m) + a2 sa_c) (1 - vm) / (1 + a3 vm), vm = sqrt(sa_m / (sa_m + mus_m (1 - g))); rho_c = Pade(b1 sa_c / sqrt(sa_c + b2 mus_c (1 - g))): a1 0.807899, a2 0.727078, a3 7.82079e-16, b1 1.94757, b2 0.0463707.

Energy of the scattered lobe: RMS 0.0169, max 0.0907 (MC range 0-0.919); fitted on 3/4 and tested on the rest: test RMS 0.0148, max 0.0505.

Total energy (all lobes): RMS 0.0170, max 0.0904.

Shape: azimuth (1 + k cos phi) / 2 pi with k = 0.3486 (phi = phi_i - phi_o as in chiang_hair_bsdf; k > 0: more light back toward the light); longitudinal mean square deviation from the specular cone 0.6605 (sin units).
