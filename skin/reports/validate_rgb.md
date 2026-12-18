# RGB -> skin parameters -> spectrum, closed loop on the NIST test half (50 subjects)

Each measured spectrum (8/h, includes the surface reflection F0) gives a white-balanced RGB under D65; the inversion fits melanin, epidermis thickness, blood and oxygenation (prior from the training half) to that RGB and returns the model spectrum F0 + c rho. 'Skin + smooth residual' adds the smoothest spectrum (cosine-8) that removes the RGB residual in the input's own RGB space (camera or observer), so the input RGB is reproduced exactly. Baselines from the same D65 RGB (CIE-observer RGB for both): the RGB product, and EXT-004's generic uplift (smoothest cosine-8 spectrum of that colour). In the camera section the baselines still start from the observer RGB of the measured spectrum, which a camera pipeline does not have: there they are an upper bound. CIEDE2000 mean / p90 / max against the measured spectrum.

## CIE observer (linear sRGB)

RGB residual after inversion: median 0.0020, max 0.0138; 4.6 ms per pixel (numpy, unbatched cost). Spectral RMS of the recovered spectrum: median 0.0312, max 0.0540 (full-spectrum fit: 0.025 / 0.032).

| illuminant | skin inversion | skin + smooth residual | generic uplift | RGB product |
|---|---|---|---|---|
| D65 | 0.74 / 1.32 / 3.77 | 0.00 / 0.00 / 0.00 | 0.00 / 0.01 / 0.01 | 0.00 / 0.00 / 0.00 |
| D50 | 0.78 / 1.56 / 3.58 | 0.75 / 1.01 / 1.23 | 1.26 / 1.51 / 1.61 | 0.44 / 0.69 / 0.80 |
| A | 1.56 / 2.27 / 3.27 | 1.65 / 2.21 / 2.78 | 3.54 / 4.23 / 4.65 | 1.74 / 2.53 / 3.55 |
| F2 | 1.53 / 2.26 / 3.95 | 1.08 / 1.39 / 1.53 | 1.37 / 1.68 / 2.08 | 5.98 / 6.66 / 7.33 |
| F11 | 2.24 / 2.98 / 3.87 | 2.05 / 2.58 / 2.82 | 2.62 / 3.32 / 3.73 | 2.31 / 2.86 / 3.93 |

Recovered against full-spectrum fits: melanin r = 0.64 (median 0.0075 vs 0.0083), blood r = 0.60 (median 0.0270 vs 0.0121).

## Canon 5D Mark II (PhysLight)

RGB residual after inversion: median 0.0023, max 0.0083; 4.7 ms per pixel (numpy, unbatched cost). Spectral RMS of the recovered spectrum: median 0.0290, max 0.0475 (full-spectrum fit: 0.025 / 0.032).

| illuminant | skin inversion | skin + smooth residual | generic uplift | RGB product |
|---|---|---|---|---|
| D65 | 1.70 / 2.49 / 4.71 | 0.70 / 1.08 / 1.39 | 0.00 / 0.01 / 0.01 | 0.00 / 0.00 / 0.00 |
| D50 | 1.19 / 1.82 / 3.69 | 0.65 / 0.78 / 1.02 | 1.26 / 1.51 / 1.61 | 0.44 / 0.69 / 0.80 |
| A | 0.97 / 1.64 / 2.48 | 1.06 / 1.38 / 1.90 | 3.54 / 4.23 / 4.65 | 1.74 / 2.53 / 3.55 |
| F2 | 2.12 / 3.32 / 5.42 | 1.50 / 2.21 / 2.64 | 1.37 / 1.68 / 2.08 | 5.98 / 6.66 / 7.33 |
| F11 | 2.21 / 3.10 / 4.52 | 2.03 / 2.61 / 2.87 | 2.62 / 3.32 / 3.73 | 2.31 / 2.86 / 3.93 |

Recovered against full-spectrum fits: melanin r = 0.69 (median 0.0082 vs 0.0083), blood r = 0.59 (median 0.0203 vs 0.0121).

