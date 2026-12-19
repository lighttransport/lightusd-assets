# Skin diffusion across a shadow edge (mtlxrender --spectral --sss-walk)

Flat skin plane (melanin 0.03, other parameters default), sun 18.4 degrees above the plane (the environment adds a little), D65, 256 px over 16.1 mm, 256 spp. Profiles are averaged over the middle half of the rows.

| channel | lit level without / with diffusion | ratio | 10-90% edge width without / with [mm] |
|---|---|---|---|
| R | 1.3442 / 1.3440 | 0.9998 | 0.051 / 1.611 |
| G | 0.7233 / 0.7232 | 0.9999 | 0.051 / 0.756 |
| B | 0.4106 / 0.4104 | 0.9997 | 0.051 / 0.542 |

| wavelength | model radius [mm] | predicted 10-90% width [mm] |
|---|---|---|
| 450 nm | 0.257 | 0.526 |
| 550 nm | 0.366 | 0.747 |
| 600 nm | 0.618 | 1.262 |
| 650 nm | 0.922 | 1.880 |
| 700 nm | 1.121 | 2.286 |

Without diffusion the edge width is the pixel footprint; with it the edge widens by the exit radius, most in red; each channel's width lies within the range its wavelengths predict. The lit level is unchanged within the noise: the lanes' radial profiles have unit mass.
