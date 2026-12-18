# RGB -> skin parameters -> spectrum, closed loop on the NIST test half (50 subjects)

Each measured spectrum (8/h, includes the surface reflection F0) gives a white-balanced RGB under D65; the inversion fits melanin, epidermis thickness, blood and oxygenation (prior from the training half) to that RGB and returns the model spectrum F0 + c rho. 'Skin + smooth residual' adds the smoothest spectrum (cosine-8) that removes the RGB residual in the input's own RGB space (camera or observer), so the input RGB is reproduced exactly. Baselines from the same D65 RGB (CIE-observer RGB for both): the RGB product, and EXT-004's generic uplift (smoothest cosine-8 spectrum of that colour). In the camera section the baselines still start from the observer RGB of the measured spectrum, which a camera pipeline does not have: there they are an upper bound. CIEDE2000 mean / p90 / max against the measured spectrum.

## CIE observer (linear sRGB)

RGB residual after inversion: median 0.0007, max 0.0113; 5.4 ms per pixel (numpy, unbatched cost). Spectral RMS of the recovered spectrum: median 0.0139, max 0.0308 (full-spectrum fit, calibrate_nist.md: 0.012 / 0.023).

| illuminant | skin inversion | skin + smooth residual | generic uplift | RGB product |
|---|---|---|---|---|
| D65 | 0.44 / 1.25 / 1.98 | 0.00 / 0.00 / 0.00 | 0.00 / 0.01 / 0.01 | 0.00 / 0.00 / 0.00 |
| D50 | 0.50 / 1.25 / 2.00 | 0.19 / 0.32 / 0.50 | 1.26 / 1.51 / 1.61 | 0.44 / 0.69 / 0.80 |
| A | 0.69 / 1.29 / 2.19 | 0.47 / 0.85 / 1.25 | 3.54 / 4.23 / 4.65 | 1.74 / 2.53 / 3.55 |
| F2 | 0.84 / 1.76 / 2.63 | 0.52 / 0.81 / 0.95 | 1.37 / 1.68 / 2.08 | 5.98 / 6.66 / 7.33 |
| F11 | 1.42 / 2.54 / 3.65 | 1.15 / 1.67 / 2.07 | 2.62 / 3.32 / 3.73 | 2.31 / 2.86 / 3.93 |

Recovered against full-spectrum fits: melanin x epidermis thickness r = 0.98 (median 0.941 vs 1.04 um), blood r = 0.85 (median 0.0155 vs 0.0142).

## Canon 5D Mark II (PhysLight)

RGB residual after inversion: median 0.0009, max 0.0085; 5.4 ms per pixel (numpy, unbatched cost). Spectral RMS of the recovered spectrum: median 0.0140, max 0.0289 (full-spectrum fit, calibrate_nist.md: 0.012 / 0.023).

| illuminant | skin inversion | skin + smooth residual | generic uplift | RGB product |
|---|---|---|---|---|
| D65 | 0.70 / 1.28 / 2.82 | 0.34 / 0.46 / 0.67 | 0.00 / 0.01 / 0.01 | 0.00 / 0.00 / 0.00 |
| D50 | 0.68 / 1.43 / 2.42 | 0.35 / 0.46 / 0.56 | 1.26 / 1.51 / 1.61 | 0.44 / 0.69 / 0.80 |
| A | 0.71 / 1.39 / 1.87 | 0.44 / 0.66 / 0.97 | 3.54 / 4.23 / 4.65 | 1.74 / 2.53 / 3.55 |
| F2 | 1.01 / 1.73 / 2.80 | 0.72 / 0.98 / 1.19 | 1.37 / 1.68 / 2.08 | 5.98 / 6.66 / 7.33 |
| F11 | 1.49 / 2.48 / 3.04 | 1.25 / 1.85 / 2.24 | 2.62 / 3.32 / 3.73 | 2.31 / 2.86 / 3.93 |

Recovered against full-spectrum fits: melanin x epidermis thickness r = 0.97 (median 1.04 vs 1.04 um), blood r = 0.78 (median 0.0152 vs 0.0142).

