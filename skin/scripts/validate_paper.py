#!/usr/bin/env python3
"""Cross-validate the closed-form skin model against a MC run under the optics of arXiv:2201.10695.
usage: validate_paper.py   (needs data/mc_paper.npz from sweep_paper.py); writes reports/validate_paper.md"""
import json, pathlib, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_optics as o

d = np.load(o.HERE / "data" / "mc_paper.npz"); p, wl, R = d["params"], d["wl"], d["Rl"]
x0 = json.loads((o.HERE / "model" / "skin_coeffs.json").read_text())["values"]; x0[3] = 0.0

def rho(x, de, mua_e, mua_d, musp):
    P, R0, K1, K2, B, _ = x
    tau = P * de * mua_e; Te = 1 / (1 + tau + tau * tau / 2 + tau ** 3 / 6)
    u = mua_d / (mua_d + musp); Rd = R0 * (1 - u) / (1 + K1 * u + K2 * u * u); T2 = Te * Te
    return T2 * Rd + B * (1 - T2) * (1 - u) ** 2

def predict(x, optics):
    return np.array([rho(x, p[i, 2], *[v for v in (lambda L: (L[0], L[2], L[3]))(optics(wl, p[i, 0], p[i, 1], p[i, 3], p[i, 4]))])
                     for i in range(len(p))])

inr = ((p[:, 0] >= 0.01) & (p[:, 0] <= 0.40) & (p[:, 2] >= 20e-4) & (p[:, 2] <= 150e-4) &
       (p[:, 3] >= 0.002) & (p[:, 3] <= 0.08) & (p[:, 4] >= 0.5))
def st(P, m=slice(None)):
    e = (P - R)[m]; return np.sqrt((e ** 2).mean()), np.abs(e).mean(), np.abs(e).max()

rows = []
Pa = predict(x0, o.layers_paper); rows.append(("A. shipped constants, paper optics as inputs", Pa))
Pb = predict(x0, o.layers);       rows.append(("B. shipped constants and shipped optics (the C code)", Pb))
fit = least_squares(lambda x: (predict(x, o.layers_paper) - R).ravel(), x0,
                    bounds=([0.2, 0.3, 0, 0, 0, 0], [20, 1, 50, 200, 0.5, 20]))
Pc = predict(fit.x, o.layers_paper); rows.append(("C. constants refitted on the paper-optics MC", Pc))
out = ["# Cross-check against the optics of Aliaga, Hery, Xia (arXiv:2201.10695)\n",
       f"MC: {len(p)} points, {int(d['photons'])} packets, melanin cubic 0.002-0.43, blood quartic 0.001-0.30, epidermis 10-250 um, "
       f"oxygenation 0-1, paper scattering law and g(lambda), n 1.40/1.40. {int(inr.sum())} of {len(p)} points lie inside the shipped model's parameter ranges.\n",
       "| case | all: RMS / mean / max | in range: RMS / mean / max |\n|---|---|---|"]
for n, P in rows:
    a, b = st(P), st(P, inr)
    out.append(f"| {n} | {a[0]:.4f} / {a[1]:.4f} / {a[2]:.4f} | {b[0]:.4f} / {b[1]:.4f} / {b[2]:.4f} |")
out.append("\nConstants (P R0 K1 K2 B RS): shipped " + ", ".join(f"{v:.4g}" for v in x0) +
           "; refitted " + ", ".join(f"{v:.4g}" for v in fit.x))
out.append(f"\nMean MC reflectance per wavelength (paper MC): {np.round(R.mean(0), 3).tolist()}")
out.append(f"Mean shipped-pipeline prediction (B): {np.round(Pb.mean(0), 3).tolist()}")
pathlib.Path(o.HERE / "reports" / "validate_paper.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
