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
theta, specular ior 1.4 roughness 0.4) is not a flat Lambert lobe: its value relative to theta = 0 is

| theta | 0 | 17 | 34 | 51 | 68 | 85 |
|---|---|---|---|---|---|---|
| LightBSDF (specular on) | 1.000 | 0.998 | 0.988 | 0.961 | 0.856 | 0.590 |
| LightBSDF (specular weight 0) | 1.000 | 0.998 | 0.988 | 0.961 | 0.856 | 0.590 |
| MC, mean of the presets above (interpolated) | 1.00 | 1.00 | 0.99 | 0.97 | 0.87 | about 0.43 |

The two agree within about 0.01 up to 70 degrees; at grazing (85 degrees) the lobe keeps 0.59 against the MC's 0.43,
i.e. it is too bright by a factor 1.4 on the outermost few degrees of a silhouette. No angular correction is applied:
the residual is confined to grazing angles and the spectral albedo error (0.025 RMS against NIST) is the larger term.
Diffusion radius: a closed form a / (mu_t (v + c)) + b d_e fitted to the MC mean exit radius has median error 17%
and 90th percentile 67%; the spectral path tracer has no random-walk subsurface, so no radius is shipped.
