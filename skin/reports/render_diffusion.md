# Skin diffusion across a shadow edge (mtlxrender --spectral --sss-walk)

Flat skin plane (melanin 0.03, other parameters default), sun 18.4 degrees above the plane (the environment adds a little), D65, 256 px over 16.1 mm, 256 spp. Profiles are averaged over the middle half of the rows.

| channel | lit level without / with diffusion | ratio | 10-90% edge width without / with [mm] |
|---|---|---|---|
| R | 1.3402 / 1.3372 | 0.9978 | 0.051 / 1.515 |
| G | 0.7494 / 0.7497 | 1.0004 | 0.051 / 0.778 |
| B | 0.4226 / 0.4229 | 1.0006 | 0.051 / 0.537 |

| wavelength | model radius [mm] | predicted 10-90% width [mm] |
|---|---|---|
| 450 nm | 0.250 | 0.519 |
| 550 nm | 0.370 | 0.768 |
| 600 nm | 0.582 | 1.206 |
| 650 nm | 0.821 | 1.701 |
| 700 nm | 0.986 | 2.043 |

Without diffusion the edge width is the pixel footprint; with it the edge widens by the exit radius, most in red; each channel's width lies within the range its wavelengths predict. The lit level is unchanged within the noise: the lanes' radial profiles have unit mass.
