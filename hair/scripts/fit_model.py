#!/usr/bin/env python3
"""Fit the scattered lobe of LightHairBSDF to the fiber MC sweep (data/mc_sweep.npz).

Unscattered lobes: Chiang's attenuations with the exact chord extinction (hair_optics.passes); no fit.
Scattered lobe energy at offset h: A_S = rho_m Im + rho_c Ic, Im / Ic the light first scattered in the
medulla / cortex (hair_optics.interception, exact), rho_m, rho_c in [0, 1] fitted escape probabilities
(rational in their arguments; see the report). Shape of the scattered lobe: azimuth (1 + k cos phi) / 2 pi and
the longitudinal spread vS about the specular cone. Writes model/hair_coeffs.json and reports/fit.md."""
import json, pathlib, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import hair_optics as o
HERE = pathlib.Path(__file__).resolve().parents[1]
d = np.load(HERE / "data" / "mc_sweep.npz"); P, E, vS, hS = d["params"], d["E"], d["vS"], d["hS"]
NH = 801; h = np.linspace(-1, 1, NH); w = np.full(NH, 1.0); w[0] = w[-1] = 0.5; w /= w.sum()

def per_h(row):
    sa_c, sa_m, mus_m, m, mus_c, g, th = row
    f, t, Im, Ic, Lc, Lm = o.interception(h, np.radians(th), sa_c, sa_m, mus_m, m, mus_c)
    A = o.lobes(f, t)
    vm = np.sqrt(sa_m / (sa_m + mus_m * (1 - g))) if sa_m + mus_m > 0 else 1.0
    return (A * w).sum(1), Im, Ic, vm, sa_c, m, mus_c * (1 - g)

feats = [per_h(r) for r in P]
Aun = np.array([f[0] for f in feats])
def pade(x): return 1 / (1 + x + x * x / 2 + x ** 3 / 6)
def rho_m(x, vm, sa, m): return pade(x[0] * sa * (1 - m) + x[1] * sa) * (1 - vm) / (1 + x[2] * vm)
def rho_c(x, sa, ms): return pade(x[3] * sa / np.sqrt(sa + x[4] * ms + 1e-12))
def model_S(x): return np.array([((rho_m(x, vm, sa, m) * Im + rho_c(x, sa, ms) * Ic) * w).sum() for _, Im, Ic, vm, sa, m, ms in feats])
ES = E[:, 4]
LO, HI = [0, 0, 0, 0, 0], [50, 50, 50, 50, 50]
fit = least_squares(lambda x: model_S(x) - ES, [1.0, 0.5, 0.1, 2.0, 0.05], bounds=(LO, HI))
x = fit.x; S = model_S(x)
idx = np.arange(len(P)); test = idx % 4 == 0; train = ~test
fit2 = least_squares(lambda x: (model_S(x) - ES)[train], x, bounds=(LO, HI))
S2 = model_S(fit2.x)
# lobe shape: azimuth (1 + k cos phi) and longitudinal spread, from the S-weighted histograms
phi = -np.pi + (np.arange(36) + 0.5) * 2 * np.pi / 36
hsum = hS.sum(0); kfit = 2 * (hsum * np.cos(phi)).sum() / hsum.sum()
vmean = (vS * ES).sum() / ES.sum()
out = ["# LightHairBSDF closed form against the fiber MC\n",
       f"{len(P)} cases, {int(d['photons'])} photons each (sa_c 0-3, medulla m 0-0.5 with mus_m 0-100, cortex voids 0-10 "
       "in half the cases, g 0-0.8, inclination 0-70 degrees).\n",
       "## Unscattered lobes (exact chord extinction, no fit)\n",
       "| lobe | RMS | max abs |", "|---|---|---|"]
for k, nmz in enumerate(["R", "TT", "TRT", "TRRT+"]):
    e = Aun[:, k] - E[:, k]; out.append(f"| {nmz} | {np.sqrt((e ** 2).mean()):.4f} | {np.abs(e).max():.4f} |")
tot = Aun.sum(1) + S - E.sum(1)
out += ["\n## Scattered lobe\n",
        f"A_S = rho_m Im + rho_c Ic with Pade(x) = 1 / (1 + x + x^2/2 + x^3/6) (rational, in (0, 1]): "
        f"rho_m = Pade(a1 sa_c (1 - m) + a2 sa_c) (1 - vm) / (1 + a3 vm), vm = sqrt(sa_m / (sa_m + mus_m (1 - g))); "
        f"rho_c = Pade(b1 sa_c / sqrt(sa_c + b2 mus_c (1 - g))): a1 {x[0]:.6g}, a2 {x[1]:.6g}, a3 {x[2]:.6g}, "
        f"b1 {x[3]:.6g}, b2 {x[4]:.6g}.\n",
        f"Energy of the scattered lobe: RMS {np.sqrt(((S - ES) ** 2).mean()):.4f}, max {np.abs(S - ES).max():.4f} "
        f"(MC range 0-{ES.max():.3f}); fitted on 3/4 and tested on the rest: test RMS "
        f"{np.sqrt(((S2 - ES)[test] ** 2).mean()):.4f}, max {np.abs(S2 - ES)[test].max():.4f}.\n",
        f"Total energy (all lobes): RMS {np.sqrt((tot ** 2).mean()):.4f}, max {np.abs(tot).max():.4f}.\n",
        f"Shape: azimuth (1 + k cos phi) / 2 pi with k = {kfit:.4f} (phi = phi_i - phi_o as in chiang_hair_bsdf; k > 0: more light back toward the light); "
        f"longitudinal mean square deviation from the specular cone {vmean:.4f} (sin units)."]
json.dump({"rho": {"a1": x[0], "a2": x[1], "a3": x[2], "b1": x[3], "b2": x[4]}, "azimuth_k": kfit, "long_msd": vmean,
           "pigments": {"eu_550": 0.697, "eu_exp": -3.33, "ph_550": 0.400, "ph_exp": -4.70}},
          open(HERE / "model" / "hair_coeffs.json", "w"), indent=1)
(HERE / "reports" / "fit.md").write_text("\n".join(out) + "\n"); print("\n".join(out))
