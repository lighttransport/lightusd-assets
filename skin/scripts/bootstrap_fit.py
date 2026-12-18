#!/usr/bin/env python3
"""Uncertainty of the closed-form constants from the finite MC sweep: refit on 8 bootstrap resamples of the
sweep points (each point keeps its 21 wavelengths) and report the spread of the constants and of the albedo of
the presets at the calibrated optics. Writes reports/bootstrap_fit.md."""
import json, pathlib, sys
from multiprocessing import Pool
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_model as m, skin_optics as o
d = np.load(o.HERE / "data" / "mc_calib.npz"); p, wl, R = d["params"].astype(float), d["wl"], d["Rl"].astype(float)
x0 = np.array(json.loads((o.HERE / "model" / "skin_coeffs.json").read_text())["values"])
cal = json.loads((o.HERE / "model" / "skin_calibration.json").read_text())
def refit(seed):
    ids = np.random.default_rng(100 + seed).integers(0, len(p), len(p))
    f = lambda x: (np.array([m.rho(x, wl, *p[i]) for i in ids]) - R[ids]).ravel()
    return least_squares(f, x0, bounds=([0.2, 0.3, 0, 0, 0], [20, 1, 50, 200, 0.5])).x
if __name__ == "__main__":
    with Pool(8) as pool: X = np.array(pool.map(refit, range(8)))
    pre = [(0.02, 40), (0.10, 60), (0.27, 90)]; w = np.array([450.0, 550.0, 650.0])
    A = np.array([[m.rho(xb, w, fm, 0.9, de * 1e-4, 0.02, 0.75, cal["kb"], cal["ad"], cal.get("vd", 0.0)) for fm, de in pre] for xb in X])
    out = ["# Bootstrap of the closed-form fit (8 resamples of the 640 sweep points)\n",
           "| constant | shipped | bootstrap mean | bootstrap std |\n|---|---|---|---|"]
    out += [f"| {n} | {v:.4g} | {X[:, k].mean():.4g} | {X[:, k].std():.2g} |" for k, (n, v) in enumerate(zip(m.NAMES, x0))]
    out.append(f"\nAlbedo of presets I, III, V at 450/550/650 nm: largest bootstrap std {A.std(0).max():.4f} "
               f"(albedo units), against the model's held-out error 0.022 and the NIST residual 0.012 (calibration v3).")
    (o.HERE / "reports" / "bootstrap_fit.md").write_text("\n".join(out) + "\n"); print("\n".join(out))
