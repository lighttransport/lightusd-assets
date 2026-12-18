# Skin model fit to the two-layer MC (v form)

Sweep `data/mc_calib.npz`: 640 Sobol points over melanin 0.002-0.40, eumelanin share, epidermis 10-150 um, blood 0.002-0.08, oxygenation 0.5-1, and the optics knobs kb 0.15-1.2, ad 30-100 cm^-1; 21 wavelengths, 10000 packets each, Lambertian incidence, specular excluded.

| constant | value |
|---|---|
| P | 2.5053 |
| R0 | 0.80746 |
| K1 | 2.6685 |
| K2 | 1.8668e-15 |
| B | 0.05578 |

| set | RMS | mean abs | max abs |
|---|---|---|---|
| train | 0.0207 | 0.0143 | 0.1569 |
| test | 0.0218 | 0.0143 | 0.1409 |
