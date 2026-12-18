# Angular dependence of skin's subsurface reflectance (MC, 100k photons)

R(theta_i) / R_lambert per preset and wavelength; the albedo model is fitted to R_lambert, and the lobe is Lambert (ratio 1).

| preset | nm | 0 deg | 30 deg | 50 deg | 70 deg | 85 deg |
|---|---|---|---|---|---|---|
| I | 450 | 1.003 | 1.027 | 1.041 | 0.954 | 0.454 |
| I | 550 | 1.002 | 1.029 | 1.036 | 0.957 | 0.454 |
| I | 650 | 1.040 | 1.045 | 1.039 | 0.925 | 0.438 |
| III | 450 | 1.068 | 1.059 | 1.036 | 0.913 | 0.432 |
| III | 550 | 1.068 | 1.064 | 1.041 | 0.915 | 0.432 |
| III | 650 | 1.070 | 1.066 | 1.029 | 0.895 | 0.419 |
| V | 450 | 0.912 | 0.934 | 1.095 | 1.094 | 0.531 |
| V | 550 | 1.032 | 1.010 | 1.044 | 0.959 | 0.452 |
| V | 650 | 1.117 | 1.091 | 1.007 | 0.857 | 0.401 |

## The shipped lobe

LightBSDF's subsurface lobe (skin on, melanin 0.1, epidermis 60 um, 550 nm; `lbs_eval`, wi along the normal, wo at
theta, specular ior 1.4 roughness 0.4) is not a flat Lambert lobe. Its value relative to theta = 0, against the MC
mean of the nine rows above (also relative to 0 degrees):

| theta | 0 | 30 | 50 | 70 | 85 |
|---|---|---|---|---|---|
| LightBSDF (specular on or off: same ratios) | 1.000 | 0.992 | 0.963 | 0.833 | 0.590 |
| MC mean of the presets | 1.000 | 1.001 | 1.006 | 0.909 | 0.431 |

The lobe is within 1% of the MC up to 30 degrees, 4% darker at 50, 8% darker at 70 and 37% brighter at 85 degrees.
No angular correction is applied: the deviations are of the same size as the spread between presets in the MC table
and the spectral albedo error (0.025 RMS against NIST) is not angle-specific; a correction would also change the lobe
shared with the RGB LightBSDF and its energy proofs. Recorded as a known limit.

Diffusion radius: a closed form a / (mu_t (v + c)) + b d_e fitted to the MC mean exit radius has median error 17%
and 90th percentile 67%; the spectral path tracer has no random-walk subsurface, so no radius is shipped.
