# Coat factor against a coated skin reference

`scripts/coat_reference.py`, 100000 photons per case, 960 coated cases: 4 skins (Sobol over melanin, eumelanin, epidermis, blood, oxygen) x [450.0, 650.0] nm x skin roughness [0.2, 0.55] x coat roughness [0.05, 0.3, 0.7] x coat ior [1.5, 2.0] x view cosines [1.0, 0.5, 0.2, 0.08, 0.03125, 0.020833, 0.015625, 0.003906, 0.000244, 6.1e-05].

Coat factor F = skin return under a full clear coat / skin return without a coat (both from the same side). MC: `mc/skin_coat.c` (air | coat | skin, GGX Smith walks at both rough interfaces); LightBSDF: `mc/lb_coat_dump.c` (coat weight 1, white tint). The skin model's own angular error cancels in the ratio.

| view cosine | mean F, MC physical | mean F, LightBSDF | LightBSDF - physical: RMS / mean | bare-weighted RMS / mean | LightBSDF - matched ior: RMS / mean |
|---|---|---|---|---|---|
| 1 | 0.910 | 0.918 | 0.071 / +0.008 (MC se 0.005) | 0.038 / +0.008 | 0.530 / +0.517 (MC se 0.003) |
| 0.5 | 0.903 | 0.918 | 0.131 / +0.015 (MC se 0.005) | 0.073 / +0.026 | 0.546 / +0.533 (MC se 0.003) |
| 0.2 | 0.890 | 0.877 | 0.277 / -0.013 (MC se 0.005) | 0.206 / -0.021 | 0.537 / +0.498 (MC se 0.003) |
| 0.08 | 0.917 | 0.673 | 0.533 / -0.244 (MC se 0.006) | 0.452 / -0.245 | 0.459 / +0.284 (MC se 0.004) |
| 0.03125 | 0.916 | 0.577 | 0.621 / -0.338 (MC se 0.007) | 0.516 / -0.283 | 0.422 / +0.186 (MC se 0.004) |
| 0.0208333 | 0.913 | 0.578 | 0.624 / -0.335 (MC se 0.007) | 0.519 / -0.278 | 0.425 / +0.189 (MC se 0.003) |
| 0.015625 | 0.917 | 0.506 | 0.666 / -0.410 (MC se 0.007) | 0.573 / -0.382 | 0.400 / +0.117 (MC se 0.004) |
| 0.00390625 | 0.917 | 0.508 | 0.655 / -0.409 (MC se 0.007) | 0.576 / -0.386 | 0.400 / +0.118 (MC se 0.004) |
| 0.000244141 | 0.922 | 0.509 | 0.645 / -0.413 (MC se 0.007) | 0.579 / -0.394 | 0.399 / +0.116 (MC se 0.004) |
| 6.10352e-05 | 0.920 | 0.509 | 0.641 / -0.412 (MC se 0.007) | 0.581 / -0.398 | 0.398 / +0.116 (MC se 0.004) |
| **on the strip [1/16384, 1/32]** | 0.917 | 0.531 | 0.642 / -0.386 (MC se 0.007) | 0.558 / -0.353 | 0.408 / +0.140 (MC se 0.004) |
| **above the strip** | 0.905 | 0.847 | 0.310 / -0.059 (MC se 0.006) | 0.232 / -0.046 | 0.519 / +0.458 (MC se 0.003) |

By coat roughness and ior (all view cosines):

| coat roughness | coat ior | LightBSDF - physical: RMS / mean | bare-weighted RMS / mean | LightBSDF - matched: RMS / mean |
|---|---|---|---|---|
| 0.05 | 1.5 | 0.321 / -0.126 (MC se 0.005) | 0.276 / -0.169 | 0.370 / +0.153 (MC se 0.003) |
| 0.05 | 2.0 | 0.288 / -0.092 (MC se 0.004) | 0.247 / -0.129 | 0.398 / +0.238 (MC se 0.002) |
| 0.3 | 1.5 | 0.569 / -0.291 (MC se 0.008) | 0.509 / -0.276 | 0.484 / +0.218 (MC se 0.005) |
| 0.3 | 2.0 | 0.484 / -0.204 (MC se 0.007) | 0.431 / -0.191 | 0.511 / +0.374 (MC se 0.003) |
| 0.7 | 1.5 | 0.833 / -0.556 (MC se 0.009) | 0.621 / -0.355 | 0.443 / +0.199 (MC se 0.006) |
| 0.7 | 2.0 | 0.526 / -0.261 (MC se 0.008) | 0.414 / -0.129 | 0.508 / +0.423 (MC se 0.004) |

Findings (written by hand after the run; rerunning the script rewrites the table above only):

- **Before and after the coat's strip pass.** The kernel before used the ordinary coat attenuation on
  the strip. Coat-factor RMS against the physical MC, on the same cases with the previous headers:

  | region | before | after |
  |---|---|---|
  | μ ≤ 1/64 | 1.089 (mean factor 0) | 0.652 (mean factor 0.508; bare-weighted 0.577) |
  | strip [1/16384, 1/32] | 0.971 | 0.642 (bare-weighted 0.558) |
  | above the strip | 0.311 | 0.310 (bare-weighted 0.232) |
- **Smooth-coat extension.** The certified extension above 1/32 lifts the μ = 1/32 row mean factor
  to 0.577 and lowers its RMS to 0.621.
- **Bare-return weighting.** The bare-weighted column weights every case by its uncoated return, so
  very dark (noisy) cases do not dominate the aggregate. It lowers the strip error from 0.642 to
  0.558 RMS because the worst cases are nearly black absorbers; the systematic sign stays negative.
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
