"""The closed-form skin model, version 2 (diffusion variable v = sqrt(u)); see ../README.md.

  tau = P de mu_ae,  Te = 1 / (1 + tau + tau^2/2 + tau^3/6)        epidermis (rational Beer-Lambert)
  v   = sqrt(mu_ad / (mu_ad + mu_sd))                                dermis: diffusion theory gives R ~ exp(-A v)
  Rd  = R0 (1 - v) / (1 + K1 v + K2 v^2)                             rational (Pade-type) form of that decay
  rho = Te^2 Rd + B (1 - Te^2) (1 - v)^2
"""
import numpy as np
import skin_optics as o

NAMES = ["P", "R0", "K1", "K2", "B"]
X0 = np.array([2.0, 0.9, 3.0, 1.0, 0.05])


def rho_opt(x, de, mua_e, mua_d, musp_d):
    P, R0, K1, K2, B = x[:5]
    tau = P * de * mua_e
    Te = 1.0 / (1.0 + tau + tau * tau / 2 + tau ** 3 / 6)
    v = np.sqrt(mua_d / (mua_d + musp_d))
    T2 = Te * Te
    return T2 * R0 * (1 - v) / (1 + K1 * v + K2 * v * v) + B * (1 - T2) * (1 - v) ** 2


def rho(x, nm, fm, eu, de, fb, s, kb=1.0, ad=o.DER_MUSP500, vd=0.0):
    me, _, md, sd = o.layers_cal(nm, fm, eu, fb, s, kb, ad, vd)
    return rho_opt(x, de, me, md, sd)
