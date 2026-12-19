# Coat factor against a coated skin reference

`scripts/coat_reference.py`, 100000 photons per case, 960 coated cases: 4 skins (Sobol over melanin, eumelanin, epidermis, blood, oxygen) x [450.0, 650.0] nm x skin roughness [0.2, 0.55] x coat roughness [0.05, 0.3, 0.7] x coat ior [1.5, 2.0] x view cosines [1.0, 0.5, 0.2, 0.08, 0.03125, 0.020833, 0.015625, 0.003906, 0.000244, 6.1e-05].

Coat factor F = skin return under a full clear coat / skin return without a coat (both from the same side). MC: `mc/skin_coat.c` (air | coat | skin, GGX Smith walks at both rough interfaces); LightBSDF: `mc/lb_coat_dump.c` (coat weight 1, white tint). The skin model's own angular error cancels in the ratio.

| view cosine | mean F, MC physical | mean F, LightBSDF | LightBSDF - physical: RMS / mean | bare-weighted RMS / mean | LightBSDF - matched ior: RMS / mean |
|---|---|---|---|---|---|
| 1 | 0.910 | 0.918 | 0.071 / +0.008 (MC se 0.005) | 0.038 / +0.008 | 0.530 / +0.518 (MC se 0.003) |
| 0.5 | 0.903 | 0.918 | 0.131 / +0.015 (MC se 0.005) | 0.073 / +0.026 | 0.546 / +0.533 (MC se 0.003) |
| 0.2 | 0.890 | 0.878 | 0.276 / -0.012 (MC se 0.005) | 0.203 / -0.019 | 0.537 / +0.500 (MC se 0.003) |
| 0.08 | 0.917 | 0.675 | 0.532 / -0.242 (MC se 0.006) | 0.451 / -0.244 | 0.460 / +0.285 (MC se 0.004) |
| 0.03125 | 0.916 | 0.578 | 0.620 / -0.337 (MC se 0.007) | 0.515 / -0.282 | 0.422 / +0.188 (MC se 0.004) |
| 0.0208333 | 0.913 | 0.579 | 0.622 / -0.334 (MC se 0.007) | 0.518 / -0.278 | 0.425 / +0.190 (MC se 0.003) |
| 0.015625 | 0.917 | 0.508 | 0.663 / -0.409 (MC se 0.007) | 0.572 / -0.381 | 0.400 / +0.118 (MC se 0.004) |
| 0.00390625 | 0.917 | 0.510 | 0.652 / -0.407 (MC se 0.007) | 0.574 / -0.385 | 0.401 / +0.119 (MC se 0.004) |
| 0.000244141 | 0.922 | 0.511 | 0.643 / -0.411 (MC se 0.007) | 0.578 / -0.393 | 0.399 / +0.118 (MC se 0.004) |
| 6.10352e-05 | 0.920 | 0.511 | 0.639 / -0.410 (MC se 0.007) | 0.580 / -0.397 | 0.399 / +0.118 (MC se 0.004) |
| **on the strip [1/16384, 1/32]** | 0.917 | 0.533 | 0.640 / -0.385 (MC se 0.007) | 0.556 / -0.352 | 0.408 / +0.142 (MC se 0.004) |
| **above the strip** | 0.905 | 0.847 | 0.309 / -0.058 (MC se 0.006) | 0.231 / -0.045 | 0.519 / +0.459 (MC se 0.003) |

By coat roughness and ior (all view cosines):

| coat roughness | coat ior | LightBSDF - physical: RMS / mean | bare-weighted RMS / mean | LightBSDF - matched: RMS / mean |
|---|---|---|---|---|
| 0.05 | 1.5 | 0.320 / -0.126 (MC se 0.005) | 0.276 / -0.168 | 0.370 / +0.153 (MC se 0.003) |
| 0.05 | 2.0 | 0.287 / -0.092 (MC se 0.004) | 0.247 / -0.129 | 0.398 / +0.239 (MC se 0.002) |
| 0.3 | 1.5 | 0.568 / -0.290 (MC se 0.008) | 0.508 / -0.275 | 0.483 / +0.219 (MC se 0.005) |
| 0.3 | 2.0 | 0.483 / -0.204 (MC se 0.007) | 0.430 / -0.190 | 0.511 / +0.374 (MC se 0.003) |
| 0.7 | 1.5 | 0.830 / -0.554 (MC se 0.009) | 0.620 / -0.354 | 0.443 / +0.201 (MC se 0.006) |
| 0.7 | 2.0 | 0.523 / -0.259 (MC se 0.008) | 0.412 / -0.128 | 0.509 / +0.424 (MC se 0.004) |

Findings (written by hand after the run; rerunning the script rewrites the table above only):

- **Before and after the coat's strip pass.** The kernel before used the ordinary coat attenuation on
  the strip. Coat-factor RMS against the physical MC, on the same cases with the previous headers:

  | region | before | after |
  |---|---|---|
  | μ ≤ 1/64 | 1.089 (mean factor 0) | 0.649 (mean factor 0.51; bare-weighted 0.576) |
  | strip [1/16384, 1/32] | 0.971 | 0.640 (bare-weighted 0.556) |
  | above the strip | 0.311 | 0.309 (bare-weighted 0.231) |
- **Smooth-coat extension.** The certified extension above 1/32 lifts the μ = 1/32 row mean factor
  from 0.498 to 0.578 and lowers its RMS from 0.645 to 0.620.
- **Bare-return weighting.** The bare-weighted column weights every case by its uncoated return, so
  very dark (noisy) cases do not dominate the aggregate. It lowers the strip error from 0.640 to
  0.556 RMS because the worst cases are nearly black absorbers; the systematic sign stays negative.
- **What remains is structural, not noise** (median MC standard error about 0.006, 90th percentile
  0.020):
  - At normal incidence the physical factor follows the coat IOR, 0.982 at 1.5 and 0.837 at 2.0;
    LightBSDF's factor follows it as 0.966 and 0.870 after the coat-IOR-dependent skin interface F0.
  - At grazing the physical factor follows coat roughness: mostly 0.2-0.6 for a smooth coat (0.05),
    and above 1 (up to 2.9) for a rough one (0.7), because the coat refracts grazing light toward the
    normal. An attenuating coat factor, which the energy bound requires, cannot represent the rough case.
- **Matched-IOR column.** The matched-IOR MC keeps 1/1.4 at the skin interface under a coat, which is
  no longer LightBSDF's model after the coat-IOR-dependent skin interface F0; it is therefore an
  upper bracket on the skin-interface mismatch, not a target.
