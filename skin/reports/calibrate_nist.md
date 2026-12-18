# Calibration of the skin optics on NIST skin reflectance

Data: Barnes, Allen, Tsai, J. Res. NIST 122, 26 (2017), doi:10.6028/jres.122.026 (NIST; see README). 100 subjects, split at random (seed 0) into 50 training and 50 test subjects. Global knobs fitted on the training half only: **kb = 0.360** (scale of the dermal bloodless absorption), **ad = 64.0 cm^-1** (dermal reduced scattering at 500 nm), **vessel diameter 15 um** (blood packaging; chosen by training loss, see the design doc). Per subject: melanin, epidermis thickness, blood, oxygenation (eumelanin share 0.9). Model compared as F0 + c rho, F0 0.0278, c 1.035.

| set | RMS per subject: median / p90 / max | mean abs | subjects at a parameter bound | 655-780 nm predicted from 400-650 nm: median RMS / mean signed |
|---|---|---|---|---|
| train | 0.0113 / 0.0178 / 0.0250 | 0.0125 | 50 of 50 | 0.0152 / -0.0049 |
| test | 0.0123 / 0.0186 / 0.0232 | 0.0129 | 50 of 50 | 0.0157 / -0.0056 |

Recovered parameters on the test half, percentiles 5 / 50 / 95:

- melanin fraction: 0.00416 / 0.0527 / 0.253
- epidermis um: 10 / 10 / 150
- blood fraction: 0.00912 / 0.0142 / 0.0237
- oxygenation: 0.5 / 0.771 / 0.997

Mean signed error on the test half by wavelength (nm: error): 380: +0.003, 420: -0.007, 460: -0.001, 500: +0.015, 540: -0.014, 580: -0.015, 620: -0.002, 660: -0.004, 700: -0.012, 740: +0.003, 780: +0.007
