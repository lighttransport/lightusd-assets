# The skin model against the model of arXiv:2201.10695

Reference: flatland MC as described in the paper (Sec. 3.2: 2D walk, 2D Henyey-Greenstein with g(lambda), start inside with a Lambertian direction, n 1.4 in both layers, exit through Fresnel 1.4 -> 1), optics of Sec. 3.1 and Table 2 (eumelanin, pheomelanin, haemoglobin with 2.303, bilirubin and beta-carotene using decadic extinction converted with ln(10)), 256 points over the paper's ranges (melanin cubic and blood quartic in [0.001, 1], epidermis 10-250 um, both ratios in [0.001, 1]), 20000 packets, 21 wavelengths. 18 points lie inside the shipped ranges. Errors are albedo units, RMS / mean abs / max.

| case | all points | inside the shipped ranges |
|---|---|---|
| A. shipped constants, paper optics | 0.0987 / 0.0775 / 0.3244 | 0.1085 / 0.0982 / 0.1844 |
| B. unclamped formula (constants and NIST-calibrated optics) | 0.0576 / 0.0414 / 0.3091 | 0.0418 / 0.0339 / 0.1279 |
| C. closed form refitted to the paper's MC (held-out quarter) | 0.0420 / 0.0272 / 0.2537 | 0.0307 / 0.0216 / 0.0843 |

Constants P R0 K1 K2 B: shipped 2.505, 0.8075, 2.669, 1.867e-15, 0.05578; refitted to the paper's model 1.508, 0.7621, 0.4445, 6.894e-27, 0.03296

Mean albedo by wavelength (every 4th of 380-780 nm): paper MC [0.104, 0.122, 0.129, 0.216, 0.291, 0.335], shipped model at the same parameters [0.063, 0.097, 0.102, 0.194, 0.255, 0.282]

## D. Fit to measured skin (NIST test half, 50 subjects, eumelanin ratio 0.9, oxygenation free in [0, 0.999])

| model | per-subject RMS median / p90 / max |
|---|---|
| arXiv:2201.10695 model (through the refitted closed form C) | 0.0305 / 0.0406 / 0.0442 |
| shipped model v3, anchored kernel at roughness 0.3 (this run) | 0.0124 / 0.0187 / 0.0231 |
| shipped model v3, closed form F0 + C rho (from `calibrate_nist.md`) | 0.0123 / 0.0186 / 0.0232 |
| shipped model v2 (homogeneous blood) | 0.0250 / 0.0296 / 0.0323 |
