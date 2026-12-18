# Skin model fit to the two-layer MC

Sweep: 512 Sobol points x 21 wavelengths (380-780 nm, 20 nm), 20000 packets each, Lambertian incidence, specular reflection excluded.

| constant | value |
|---|---|
| P | 2.1733 |
| R0 | 0.54298 |
| K1 | 6.2994 |
| K2 | 3.182e-08 |
| B | 0.030135 |
| RS | 1.5976 |

| set | RMS | mean abs | max abs |
|---|---|---|---|
| train | 0.0134 | 0.0087 | 0.1218 |
| test | 0.0140 | 0.0093 | 0.0970 |

Radius: scale RS fitted to the MC mean exit radius; log-ratio spread 0.802.
