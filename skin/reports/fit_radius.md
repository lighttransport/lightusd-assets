# Skin exit radius: closed form against the layered MC

13437 cases (640 parameter sets x 21 wavelengths, albedo > 0.003, 10000 photons each). rbar = D ell (c0 / v + c1) + (1 - D) c2 d_e; coefficients c0 0.241871, c1 1.43322, c2 0.372709.

Relative error of the mean exit radius: median 0.114, p90 0.465; weighted by the returned light (what an image shows): median 0.074, p90 0.222.

| albedo | cases | median | p90 |
|---|---|---|---|
| 0-0.02 | 1312 | 0.435 | 1.822 |
| 0.02-0.05 | 1585 | 0.326 | 0.630 |
| 0.05-0.2 | 4669 | 0.141 | 0.392 |
| 0.2-1 | 5871 | 0.072 | 0.179 |

The darkest cases (albedo below 0.02) return few MC photons and little light; their radius matters least in an image and is the noisiest.
