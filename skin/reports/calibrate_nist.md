# Calibration of the skin optics on NIST skin reflectance

Data: Barnes, Allen, Tsai, J. Res. NIST 122, 26 (2017), doi:10.6028/jres.122.026 (NIST; see README). 100 subjects, split at random (seed 0) into 50 training and 50 test subjects. Global knobs fitted on the training half only: **kb = 0.570** (scale of the dermal bloodless absorption), **ad = 86.0 cm^-1** (dermal reduced scattering at 500 nm). Per subject: melanin, epidermis thickness, blood, oxygenation (eumelanin share 0.9). Model compared as F0 + c rho, F0 0.0278, c 1.035.

| set | RMS per subject: median / p90 / max | mean abs | subjects at a parameter bound | 655-780 nm predicted from 400-650 nm: median RMS / mean signed |
|---|---|---|---|---|
| train | 0.0232 / 0.0294 / 0.0324 | 0.0235 | 48 of 50 | 0.0198 / -0.0138 |
| test | 0.0250 / 0.0296 / 0.0323 | 0.0246 | 49 of 50 | 0.0235 / -0.0152 |
| test, uncalibrated (kb 1, ad 46) | 0.0371 / 0.0501 / 0.0605 | 0.0373 | 50 of 50 | 0.0597 / -0.0580 |

Recovered parameters on the test half, percentiles 5 / 50 / 95:

- melanin fraction: 0.00243 / 0.00834 / 0.258
- epidermis um: 10 / 150 / 150
- blood fraction: 0.00775 / 0.0121 / 0.0217
- oxygenation: 0.5 / 0.833 / 0.989

Mean signed error on the test half by wavelength (nm: error): 380: -0.004, 420: -0.065, 460: +0.004, 500: +0.024, 540: -0.001, 580: +0.001, 620: -0.001, 660: -0.009, 700: -0.018, 740: -0.002, 780: +0.005
