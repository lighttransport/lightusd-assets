# Cuticle tilt: fiber Monte Carlo against chiang_hair_bsdf's lobe shifts

fiber_mc with the surface normal tilted by alpha (all surface events), 4e5 photons per case, offset h uniform. Shift = energy-weighted mean of theta_o + theta_i minus its untilted value. Expected magnitudes: R 2 alpha, TT alpha, TRT 4 alpha (chiang_hair_bsdf / Marschner et al.); ratio 1 is agreement.

| alpha | sigma_a | theta_i | R shift / 2a | TT shift / a | TRT shift / 4a | energy change R, TT, TRT, TRRT |
|---|---|---|---|---|---|---|
| 2 | 0.2 | 0 | 0.61 | 1.28 | 1.05 | -0.0000, -0.0009, -0.0011, -0.0010 |
| 2 | 0.2 | 10 | 0.60 | 1.30 | 1.05 | +0.0015, +0.0037, -0.0013, -0.0007 |
| 2 | 0.2 | 30 | 0.58 | 1.54 | 1.15 | +0.0046, +0.0060, -0.0032, -0.0018 |
| 2 | 0.2 | 50 | 0.59 | 2.24 | 1.45 | +0.0135, +0.0152, -0.0086, -0.0030 |
| 2 | 1 | 0 | 0.61 | 1.30 | 1.05 | +0.0001, -0.0004, -0.0001, -0.0000 |
| 2 | 1 | 10 | 0.60 | 1.32 | 1.06 | +0.0013, +0.0005, -0.0001, -0.0000 |
| 2 | 1 | 30 | 0.58 | 1.56 | 1.15 | +0.0042, +0.0024, -0.0001, -0.0000 |
| 2 | 1 | 50 | 0.59 | 2.26 | 1.46 | +0.0121, +0.0051, -0.0002, -0.0000 |
| 3 | 0.2 | 0 | 0.61 | 1.28 | 1.05 | -0.0001, -0.0026, -0.0024, -0.0014 |
| 3 | 0.2 | 10 | 0.59 | 1.30 | 1.05 | +0.0022, +0.0044, -0.0019, -0.0010 |
| 3 | 0.2 | 30 | 0.57 | 1.52 | 1.14 | +0.0071, +0.0064, -0.0044, -0.0020 |
| 3 | 0.2 | 50 | 0.57 | 2.18 | 1.40 | +0.0204, +0.0159, -0.0112, -0.0032 |
| 3 | 1 | 0 | 0.61 | 1.30 | 1.06 | +0.0001, -0.0009, -0.0002, -0.0000 |
| 3 | 1 | 10 | 0.60 | 1.32 | 1.06 | +0.0020, +0.0011, -0.0001, -0.0000 |
| 3 | 1 | 30 | 0.57 | 1.54 | 1.14 | +0.0067, +0.0037, -0.0002, -0.0000 |
| 3 | 1 | 50 | 0.57 | 2.19 | 1.40 | +0.0195, +0.0060, -0.0004, -0.0000 |
| 5 | 0.2 | 0 | 0.61 | 1.28 | 1.07 | +0.0003, -0.0078, -0.0060, -0.0019 |
| 5 | 0.2 | 10 | 0.59 | 1.29 | 1.06 | +0.0031, +0.0035, -0.0031, -0.0017 |
| 5 | 0.2 | 30 | 0.56 | 1.49 | 1.11 | +0.0118, +0.0062, -0.0059, -0.0022 |
| 5 | 0.2 | 50 | 0.55 | 2.08 | 1.32 | +0.0340, +0.0133, -0.0146, -0.0034 |
| 5 | 1 | 0 | 0.61 | 1.30 | 1.07 | +0.0002, -0.0027, -0.0005, -0.0000 |
| 5 | 1 | 10 | 0.59 | 1.31 | 1.06 | +0.0033, +0.0010, -0.0002, -0.0000 |
| 5 | 1 | 30 | 0.56 | 1.51 | 1.12 | +0.0113, +0.0045, -0.0003, -0.0000 |
| 5 | 1 | 50 | 0.55 | 2.09 | 1.33 | +0.0336, +0.0067, -0.0004, -0.0000 |

Mean ratio over all cases: R 0.59, TT 1.57, TRT 1.16 (range R 0.55-0.61, TT 1.28-2.26, TRT 1.05-1.46).

Facet-calibrated factors (model/tilt_coeffs.json, used when light_hair_bsdf facet_shifts is on): k_R = 0.585, k_TT = 1.283 + 1.600 (1/cos theta - 1), k_TRT = 1.050 + 0.613 (1/cos theta - 1); largest residual of the ratio: R 0.034, TT 0.094, TRT 0.066.

Reading: the shifts have chiang_hair_bsdf's signs and order, but not its sizes once averaged over the offset h. TRT is close (about 1.1-1.3 times 4 alpha, growing with inclination). TT moves about 1.3 times alpha near normal inclination and twice alpha at 50 degrees. R moves about 0.6 times 2 alpha: 2 alpha is the shift at normal incidence on the facet (h = 0), and it shrinks toward grazing offsets, where Fresnel puts most of R's energy. LightHairBSDF keeps chiang_hair_bsdf's shifts (the node's normative behaviour) by default, so its highlight positions differ from this facet model by these factors; with facet_shifts on it uses the calibrated factors above. The tilt also moves energy: up to +0.034 into R at 50 degrees inclination for alpha 5, which the energy fit (made without tilt) does not include.
