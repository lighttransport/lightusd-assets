# Validation against the NIST reference data set of human skin reflectance

Data: P. Y. Barnes, D. Allen, B. K. Tsai, *Reference data set of human skin reflectance*, J. Res. NIST 122, 26 (2017), doi:10.6028/jres.122.026; 100 subjects, inner right forearm, 8/h directional-hemispherical reflectance factor (integrating sphere), mean of three scans, 3 nm. The data are NIST's (17 U.S.C. 105; https://www.nist.gov/open/license): here they are resampled to a 5 nm grid, 380-780 nm. The model is compared as `F0 + c rho` with F0 = 0.0278 (n = 1.4) and c = 1.046 (MC normal over Lambertian incidence).

## 1. Parameter-free range

| wavelength | measured min / p10 / median / p90 / max | model range (darkest preset to palest) |
|---|---|---|
| 450 nm | 0.073 / 0.181 / 0.264 / 0.309 / 0.356 | 0.050 to 0.411 |
| 550 nm | 0.114 / 0.244 / 0.327 / 0.378 / 0.416 | 0.052 to 0.460 |
| 650 nm | 0.263 / 0.485 / 0.576 / 0.620 / 0.657 | 0.064 to 0.520 |
| 750 nm | 0.398 / 0.554 / 0.608 / 0.649 / 0.676 | 0.085 to 0.538 |

## 2. Per-subject fit, 380-780 nm, 4 free parameters (eumelanin share fixed at 0.9)

| optics | RMS (median / max over subjects) | mean abs | max abs error | subjects with RMS < 0.01 | at a bound |
|---|---|---|---|---|---|
| shipped optics | 0.0550 / 0.0935 | 0.0479 | 0.1555 | 0 of 100 | 100 |
| arXiv:2201.10695 optics | 0.0621 / 0.1046 | 0.0530 | 0.1713 | 0 of 100 | 100 |

## 3. Extrapolation: fit 400-650 nm, predict 655-780 nm

| optics | RMS of the prediction (median / max over subjects) | mean signed error |
|---|---|---|
| shipped optics | 0.0934 / 0.1455 | -0.0926 |
| arXiv:2201.10695 optics | 0.1021 / 0.1602 | -0.1011 |

## Recovered parameters (shipped optics): percentiles 5 / 50 / 95

- melanin fraction: 0.01 / 0.01 / 0.128
- epidermis um: 20 / 20 / 20
- blood fraction: 0.00744 / 0.0158 / 0.0327
- oxygenation: 0.719 / 1 / 1

Worst subject (shipped optics): 88 RMS 0.0935; parameters [0.01, 20.0, 0.007, 1.0]
