# Skin diffusion across a shadow edge (mtlxrender --spectral --sss-walk)

Flat skin plane (melanin 0.03, other parameters default), sun 18.4 degrees above the plane (the environment adds a little), D65, 256 px over 16.1 mm, 256 spp. Profiles are averaged over the middle half of the rows.

| channel | lit level without / with diffusion | ratio | 10-90% edge width without / with [mm] |
|---|---|---|---|
| R | 1.3407 / 1.3393 | 0.9989 | 0.051 / 1.485 |
| G | 0.7482 / 0.7482 | 1.0000 | 0.051 / 0.771 |
| B | 0.4217 / 0.4217 | 1.0000 | 0.051 / 0.529 |

| wavelength | model radius [mm] | predicted 10-90% width [mm] |
|---|---|---|
| 450 nm | 0.250 | 0.519 |
| 550 nm | 0.370 | 0.768 |
| 600 nm | 0.582 | 1.206 |
| 650 nm | 0.821 | 1.701 |
| 700 nm | 0.986 | 2.043 |

Without diffusion the edge width is the pixel footprint; with it the edge widens by the exit radius, most in red; each channel's width lies within the range its wavelengths predict. The lit level is unchanged within the noise: the lanes' radial profiles have unit mass.
