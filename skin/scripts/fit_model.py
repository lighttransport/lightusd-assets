#!/usr/bin/env python3
"""Fit skin_model to the MC sweep; writes model/skin_coeffs.json and reports/fit.md."""
import json, pathlib, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_model as m, skin_optics as o

d = np.load(o.HERE / "data" / "mc_sweep.npz")
p, wl, R, rb = d["params"], d["wl"], d["Rl"], d["rbar"]
rng = np.random.default_rng(0)
idx = rng.permutation(len(p)); ntr = int(0.75 * len(p)); tr, te = idx[:ntr], idx[ntr:]

def pred(x, ids):
    out = np.empty((len(ids), len(wl)))
    for k, i in enumerate(ids): out[k] = m.rho(x, wl, p[i, 0], p[i, 1], p[i, 2], p[i, 3], p[i, 4])
    return out

def resid(x): return (pred(x, tr) - R[tr]).ravel()

lo = np.array([0.2, 0.5, 0.0, 0.0, 0.0, 0.1]); hi = np.array([20, 1.0, 50, 200, 0.5, 20])
sol = least_squares(resid, m.X0, bounds=(lo, hi), method="trf")
x = sol.x
def stats(ids):
    e = pred(x, ids) - R[ids]
    return float(np.sqrt((e ** 2).mean())), float(np.abs(e).max()), float(np.abs(e).mean())
# radius scale: fit RS to the MC mean exit radius (normal incidence) in log space
rad = np.array([[m.radius(x, wl, p[i, 3], p[i, 4])[j] for j in range(len(wl))] for i in range(len(p))])
ok = rb > 0
x[5] = float(np.exp(np.median(np.log(rb[ok] / rad[ok]))))
rr = np.log(rb[ok] / (x[5] * rad[ok] / 1.0 * 1.0)); 
tr_s, te_s = stats(tr), stats(te)
out = {"names": m.NAMES, "values": [float(v) for v in x], "rms_train": tr_s[0], "rms_test": te_s[0],
       "max_test": te_s[1], "photons": int(d["photons"]), "points": int(len(p)),
       "radius_log_spread": float(rr.std())}
(o.HERE / "model" / "skin_coeffs.json").write_text(json.dumps(out, indent=2) + "\n")
(o.HERE / "reports" / "fit.md").write_text(
    "# Skin model fit to the two-layer MC\n\n"
    f"Sweep: {len(p)} Sobol points x {len(wl)} wavelengths (380-780 nm, 20 nm), {int(d['photons'])} packets each, "
    "Lambertian incidence, specular reflection excluded.\n\n"
    "| constant | value |\n|---|---|\n" + "\n".join(f"| {n} | {v:.5g} |" for n, v in zip(m.NAMES, x)) +
    f"\n\n| set | RMS | mean abs | max abs |\n|---|---|---|---|\n| train | {tr_s[0]:.4f} | {tr_s[2]:.4f} | {tr_s[1]:.4f} |\n"
    f"| test | {te_s[0]:.4f} | {te_s[2]:.4f} | {te_s[1]:.4f} |\n\n"
    f"Radius: scale RS fitted to the MC mean exit radius; log-ratio spread {rr.std():.3f}.\n")
print(json.dumps(out, indent=2))
