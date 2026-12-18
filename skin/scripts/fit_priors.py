#!/usr/bin/env python3
"""Gaussian prior (in the logit coordinates of skin_invert) of the four skin parameters, from full-spectrum fits
to the NIST training half only (the split of skin_calibration.json). Writes model/skin_prior.json."""
import csv, json, pathlib, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_invert as si
cal = json.loads((si.HERE / "model" / "skin_calibration.json").read_text())
rows = list(csv.reader(open(si.HERE / "data" / "nist" / "skinrefl_v3.csv", encoding="latin-1")))
h = next(i for i, r in enumerate(rows) if r and r[0] == "Wavelength (nm)")
body = np.array([[float(v) for v in r[:401]] for r in rows[h + 1:] if r and r[0].replace(".", "").isdigit()])
sk = si.Skin(cal["F0"], cal["C"]); Z = []
for k in cal["train"]:
    y = np.interp(si.NM, body[:, 0], body[:, 4 + 4 * k]); best = None
    for z0 in ([-2, 0, -1, 0], [0, 1, 0, 1], [-3, -1, 1, -1]):
        r = least_squares(lambda z: sk.spectrum(si.z_to_q(np.array(z)))[0] - y, z0)
        if best is None or r.cost < best.cost: best = r
    Z.append(np.clip(best.x, -6, 6))
Z = np.array(Z); mu, s = Z.mean(0), np.maximum(Z.std(0), 0.5)
json.dump({"mu": mu.tolist(), "s": s.tolist(), "from": "NIST training half, full-spectrum fits, logit coordinates",
           "q_median": np.median(si.z_to_q(Z), 0).tolist()}, open(si.HERE / "model" / "skin_prior.json", "w"), indent=1)
print("prior mu", np.round(mu, 2), "s", np.round(s, 2), "median q", np.round(np.median(si.z_to_q(Z), 0), 4))
