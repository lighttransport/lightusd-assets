"""The invented closed-form skin model (rational functions only; see ../README.md).

  tau   = P * de * mu_ae(l)                      epidermal optical depth (P: path factor)
  Te    = 1 / (1 + tau + tau^2/2 + tau^3/6)      rational Beer-Lambert, in (0, 1]
  u     = mu_ad / (mu_ad + mu_sd)                dermal absorption fraction, in [0, 1]
  Rd    = R0 (1 - u) / (1 + K1 u + K2 u^2)       dermal diffuse reflectance (van de Hulst shape)
  rho   = Te^2 Rd + B (1 - Te^2) (1 - u)^2       skin albedo; B: epidermal back-scatter share
  radius= RS / (mu_ad + mu_sd)                   diffusion length [cm]
"""
import numpy as np
import skin_optics as o

NAMES = ["P", "R0", "K1", "K2", "B", "RS"]
X0 = np.array([2.0, 0.9, 3.0, 5.0, 0.05, 1.0])


def rho(x, nm, fm, eu, de, fb, s):
    P, R0, K1, K2, B, _ = x
    mua_e, _, mua_d, musp_d = o.layers(nm, fm, eu, fb, s)
    tau = P * de * mua_e
    Te = 1.0 / (1.0 + tau + tau * tau / 2 + tau ** 3 / 6)
    u = mua_d / (mua_d + musp_d)
    Rd = R0 * (1 - u) / (1 + K1 * u + K2 * u * u)
    T2 = Te * Te
    return T2 * Rd + B * (1 - T2) * (1 - u) ** 2


def radius(x, nm, fb, s):
    _, _, mua_d, musp_d = o.layers(nm, 0.0, 1.0, fb, s)
    return x[5] / (mua_d + musp_d)
