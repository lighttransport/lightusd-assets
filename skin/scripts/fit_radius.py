#!/usr/bin/env python3
"""Fit the dermal exit radius of the layered MC (data/mc_calib.npz, rbar: mean exit radius at normal incidence,
weighted by exit weight) with the closed form used by LightRT's skin BSSRDF:
    rbar = D * ell * (c0 / v + c1) + (1 - D) * c2 d_e,
a mixture of the dermal light (share D = Te^2 Rd / rho, radius from the dermal transport) and the epidermal
back-scatter (share 1 - D, radius of the order of the epidermis thickness d_e);
ell = 1 / (mu_a,d + mu_s',d) (dermal transport mean free path), v the dermal diffusion variable.
Writes model/skin_radius.json and reports/fit_radius.md (errors, also weighted by the returned light)."""
import json, pathlib, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_optics as o

x = np.array(json.loads((o.HERE / "model" / "skin_coeffs.json").read_text())["values"]); Pp, R0, K1, K2, B = x[:5]
d = np.load(o.HERE / "data" / "mc_calib.npz"); P, rb, WL, Rn = d["params"], d["rbar"], d["wl"], d["Rn"]
rows = []
for k, (fm, eu, de, fb, sat, kb, ad) in enumerate(P):
    me, se, md, sd = o.layers_cal(WL, fm, eu, fb, sat, kb, ad); msp = sd
    tau = Pp * de * me; Te = 1 / (1 + tau + tau ** 2 / 2 + tau ** 3 / 6); v = np.sqrt(md / (md + msp))
    derm = Te ** 2 * R0 * (1 - v) / (1 + K1 * v + K2 * v * v); epi = B * (1 - Te ** 2) * (1 - v) ** 2
    for i in range(len(WL)): rows.append((rb[k, i], derm[i] / (derm[i] + epi[i]), 1 / (md[i] + msp[i]), v[i], Rn[k, i], de))
Y, D, L, V, A, DE = np.array(rows).T
ok = (Y > 0) & (A > 0.003)
pred = lambda c, D, L, V, DE: D * L * (c[0] / V + c[1]) + (1 - D) * c[2] * DE
f = least_squares(lambda c: np.log(pred(c, D[ok], L[ok], V[ok], DE[ok]) / Y[ok]), [0.036, 0.63, 0.33],
                  bounds=([0, 0, 0], [10, 10, 5]))
e = np.abs(pred(f.x, D[ok], L[ok], V[ok], DE[ok]) / Y[ok] - 1); w = A[ok]
def wq(q):
    i = np.argsort(e); c = np.cumsum(w[i]); return e[i][np.searchsorted(c, q * c[-1])]
out = ["# Skin exit radius: closed form against the layered MC\n",
       f"{ok.sum()} cases (640 parameter sets x 21 wavelengths, albedo > 0.003, 10000 photons each). "
       "rbar = D ell (c0 / v + c1) + (1 - D) c2 d_e; coefficients "
       f"c0 {f.x[0]:.6g}, c1 {f.x[1]:.6g}, c2 {f.x[2]:.6g}.\n",
       f"Relative error of the mean exit radius: median {np.median(e):.3f}, p90 {np.percentile(e, 90):.3f}; "
       f"weighted by the returned light (what an image shows): median {wq(0.5):.3f}, p90 {wq(0.9):.3f}.\n",
       "| albedo | cases | median | p90 |", "|---|---|---|---|"]
for lo, hi in ((0, 0.02), (0.02, 0.05), (0.05, 0.2), (0.2, 1)):
    m = (A[ok] >= lo) & (A[ok] < hi)
    out.append(f"| {lo}-{hi} | {m.sum()} | {np.median(e[m]):.3f} | {np.percentile(e[m], 90):.3f} |")
out.append("\nThe darkest cases (albedo below 0.02) return few MC photons and little light; their radius matters "
           "least in an image and is the noisiest.")
(o.HERE / "model" / "skin_radius.json").write_text(json.dumps({"form": "D*ell*(c0/v+c1)+(1-D)*c2*de", "c": f.x.tolist()}, indent=1) + "\n")
(o.HERE / "reports" / "fit_radius.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
