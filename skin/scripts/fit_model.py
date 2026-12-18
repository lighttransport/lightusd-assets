#!/usr/bin/env python3
"""Fit the closed form (skin_model, v form) to the calibration MC sweep (data/mc_calib.npz, which spans the
optics knobs kb, ad as well as the skin parameters). Writes model/skin_coeffs.json and reports/fit.md."""
import json, pathlib, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_model as m, skin_optics as o

d = np.load(o.HERE / "data" / "mc_calib.npz")
p, wl, R = d["params"], d["wl"], d["Rl"]
idx = np.random.default_rng(0).permutation(len(p)); ntr = int(0.75 * len(p)); tr, te = idx[:ntr], idx[ntr:]
pred = lambda x, ids: np.array([m.rho(x, wl, *p[i]) for i in ids])
sol = least_squares(lambda x: (pred(x, tr) - R[tr]).ravel(), m.X0,
                    bounds=([0.2, 0.3, 0, 0, 0], [20, 1, 50, 200, 0.5]))
x = sol.x
def st(ids):
    e = pred(x, ids) - R[ids]; return np.sqrt((e ** 2).mean()), np.abs(e).mean(), np.abs(e).max()
a, b = st(tr), st(te)
old = json.loads((o.HERE / "model" / "skin_coeffs.json").read_text()) if (o.HERE / "model" / "skin_coeffs.json").exists() else {}
out = dict(old, form="v", names=m.NAMES, values=[float(v) for v in x], rms_train=a[0], rms_test=b[0], max_test=b[2],
           photons=int(d["photons"]), points=int(len(p)))
(o.HERE / "model" / "skin_coeffs.json").write_text(json.dumps(out, indent=2) + "\n")
(o.HERE / "reports" / "fit.md").write_text(
    "# Skin model fit to the two-layer MC (v form)\n\n"
    f"Sweep `data/mc_calib.npz`: {len(p)} Sobol points over melanin 0.002-0.40, eumelanin share, epidermis 10-150 um, "
    "blood 0.002-0.08, oxygenation 0.5-1, and the optics knobs kb 0.15-1.2, ad 30-100 cm^-1; "
    f"{len(wl)} wavelengths, {int(d['photons'])} packets each, Lambertian incidence, specular excluded.\n\n"
    "| constant | value |\n|---|---|\n" + "\n".join(f"| {n} | {v:.5g} |" for n, v in zip(m.NAMES, x)) +
    f"\n\n| set | RMS | mean abs | max abs |\n|---|---|---|---|\n| train | {a[0]:.4f} | {a[1]:.4f} | {a[2]:.4f} |\n"
    f"| test | {b[0]:.4f} | {b[1]:.4f} | {b[2]:.4f} |\n")
print(json.dumps(out, indent=2))
