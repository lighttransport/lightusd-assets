# Coat factor against a coated skin reference

`scripts/coat_reference.py`, 20000 photons per case, 960 coated cases: 4 skins (Sobol over melanin, eumelanin, epidermis, blood, oxygen) x [450.0, 650.0] nm x skin roughness [0.2, 0.55] x coat roughness [0.05, 0.3, 0.7] x coat ior [1.5, 2.0] x view cosines [1.0, 0.5, 0.2, 0.08, 0.03125, 0.020833, 0.015625, 0.003906, 0.000244, 6.1e-05].

Coat factor F = skin return under a full clear coat / skin return without a coat (both from the same side). MC: `mc/skin_coat.c` (air | coat | skin, GGX Smith walks at both rough interfaces); LightBSDF: `mc/lb_coat_dump.c` (coat weight 1, white tint). The skin model's own angular error cancels in the ratio.

| view cosine | mean F, MC physical | mean F, LightBSDF | LightBSDF - physical: RMS / mean | LightBSDF - matched ior: RMS / mean |
|---|---|---|---|---|
| 1 | 0.908 | 0.907 | 0.081 / -0.001 (MC se 0.011) | 0.521 / +0.507 (MC se 0.006) |
| 0.5 | 0.906 | 0.907 | 0.139 / +0.001 (MC se 0.011) | 0.538 / +0.522 (MC se 0.006) |
| 0.2 | 0.891 | 0.875 | 0.277 / -0.016 (MC se 0.011) | 0.533 / +0.496 (MC se 0.007) |
| 0.08 | 0.917 | 0.679 | 0.533 / -0.238 (MC se 0.014) | 0.463 / +0.290 (MC se 0.008) |
| 0.03125 | 0.906 | 0.496 | 0.636 / -0.410 (MC se 0.016) | 0.403 / +0.106 (MC se 0.008) |
| 0.0208333 | 0.904 | 0.583 | 0.617 / -0.321 (MC se 0.015) | 0.432 / +0.195 (MC se 0.008) |
| 0.015625 | 0.918 | 0.518 | 0.669 / -0.400 (MC se 0.016) | 0.410 / +0.129 (MC se 0.008) |
| 0.00390625 | 0.914 | 0.521 | 0.649 / -0.393 (MC se 0.016) | 0.410 / +0.131 (MC se 0.008) |
| 0.000244141 | 0.926 | 0.521 | 0.645 / -0.404 (MC se 0.017) | 0.409 / +0.127 (MC se 0.008) |
| 6.10352e-05 | 0.922 | 0.521 | 0.642 / -0.401 (MC se 0.017) | 0.407 / +0.127 (MC se 0.009) |
| **on the strip [1/16384, 1/32]** | 0.915 | 0.527 | 0.643 / -0.388 (MC se 0.016) | 0.412 / +0.136 (MC se 0.008) |
| **above the strip** | 0.906 | 0.842 | 0.311 / -0.063 (MC se 0.012) | 0.515 / +0.454 (MC se 0.007) |

By coat roughness and ior (all view cosines):

| coat roughness | coat ior | LightBSDF - physical: RMS / mean | LightBSDF - matched: RMS / mean |
|---|---|---|---|
| 0.05 | 1.5 | 0.331 / -0.147 (MC se 0.010) | 0.363 / +0.132 (MC se 0.007) |
| 0.05 | 2.0 | 0.298 / -0.097 (MC se 0.010) | 0.405 / +0.232 (MC se 0.005) |
| 0.3 | 1.5 | 0.567 / -0.294 (MC se 0.017) | 0.477 / +0.213 (MC se 0.010) |
| 0.3 | 2.0 | 0.481 / -0.189 (MC se 0.015) | 0.521 / +0.388 (MC se 0.007) |
| 0.7 | 1.5 | 0.838 / -0.572 (MC se 0.021) | 0.432 / +0.181 (MC se 0.013) |
| 0.7 | 2.0 | 0.518 / -0.250 (MC se 0.018) | 0.515 / +0.432 (MC se 0.008) |

Findings (written by hand after the run; rerunning the script rewrites the table above only):

- **Before and after the coat's strip pass.** The kernel before used the ordinary coat attenuation on
  the strip. Coat-factor RMS against the physical MC, recomputed on the same cases with the previous
  headers:

  | region | before | after |
  |---|---|---|
  | μ ≤ 1/64 | 1.089 (mean factor 0) | 0.652 (mean factor 0.52) |
  | strip [1/16384, 1/32] | 0.971 | 0.643 |
  | above the strip | 0.311 | 0.311 |
- **What remains is structural, not noise** (MC standard error about 0.016):
  - At normal incidence the physical factor follows the coat IOR: about 0.97 at 1.5 and 0.80 at 2.0.
    LightBSDF's factor follows it less: 0.94 and 0.87.
  - At grazing the physical factor follows coat roughness: 0.2-0.5 for a smooth coat, and above 1 (up
    to 2.9) for a rough one, because the coat refracts grazing light toward the normal. An attenuating
    coat factor, which the energy bound requires, cannot represent the rough case.
- **Matched-IOR column.** LightBSDF keeps 1/1.4 at the skin interface under a coat. The matched-IOR MC
  applies that assumption inside a two-interface stack, which is not a physical material. It traps more
  light, so its factors are lower. It brackets the assumption; it is not a target.
