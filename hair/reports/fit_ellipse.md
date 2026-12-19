# Eccentricity correction: fit

fiber_mc, 3e5 photons, absorption per equal-area radius [0.02, 0.1, 0.3, 0.6, 1.0, 2.0], inclination [0, 20, 40, 60] degrees, aspect [1.0, 0.9, 0.8, 0.7, 0.6] (orientation uniform, equal cross-section area).

f2 = min(1, f + kappa (1 - b)^q (1 + r sin^2 theta) (1 - f)), kappa = 0.5019, q = 1.1327, r = 2.5150.

| lobe | round fiber (chiang) RMS / max | with the correction RMS / max |
|---|---|---|
| R | 0.0022 / 0.0064 | 0.0022 / 0.0064 |
| TT | 0.0929 / 0.3931 | 0.0136 / 0.0635 |
| TRT | 0.0549 / 0.2192 | 0.0233 / 0.1315 |
| TRRT+ | 0.0292 / 0.1648 | 0.0144 / 0.0718 |

Total energy: round-fiber error RMS 0.0204, corrected 0.0155. At b = 1 the correction is zero (the b = 1 rows measure the MC noise and the h quadrature: RMS 0.0005).
