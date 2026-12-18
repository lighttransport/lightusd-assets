#!/usr/bin/env python3
"""Validate the skin model against the NIST reference data set of human skin reflectance
(P. Y. Barnes, D. Allen, B. K. Tsai, J. Res. NIST 122 (2017), 100 subjects, inner right forearm, 8/h
directional-hemispherical reflectance factor, integrating sphere, 3 nm). Run scripts/fetch_nist.sh first.

1. parameter-free: the measured range at 450/550/650 nm against the model's albedo range
2. per-subject fit of (melanin, epidermis thickness, blood, oxygenation) to the 3-scan average, with the
   shipped optics and with the optics of arXiv:2201.10695; the model is compared as  F0 + c * rho  (the
   8/h sphere also collects the front-surface reflection F0, and rho is fitted to Lambertian incidence)
3. extrapolation: fit on 400-650 nm, predict 650-780 nm
Writes reports/validate_nist.md."""
import csv, json, pathlib, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_optics as o

rows = list(csv.reader(open(o.HERE / "data" / "nist" / "skinrefl_v3.csv", encoding="latin-1")))
h = next(i for i, r in enumerate(rows) if r and r[0] == "Wavelength (nm)")
body = np.array([[float(c) for c in r[:401]] for r in rows[h + 1:] if r and r[0].replace(".", "").isdigit()])
wl_all = body[:, 0]; avg = body[:, 4::4][:, :100]           # columns: R1 R2 R3 Average per subject
nm = np.arange(380.0, 781.0, 5.0)
M = np.stack([np.interp(nm, wl_all, avg[:, k]) for k in range(avg.shape[1])])   # subjects x wavelengths
F0 = ((1.4 - 1) / (1.4 + 1)) ** 2
sw = np.load(o.HERE / "data" / "mc_sweep.npz"); ok = sw["Rl"] > 0.03
C = float(np.median(sw["Rn"][ok] / sw["Rl"][ok]))          # normal-incidence over Lambertian reflectance
x0 = json.loads((o.HERE / "model" / "skin_coeffs.json").read_text())["values"]; x0[3] = 0.0

def rho(optics, fm, eu, de_um, fb, s, w=nm):
    me, _, md, sd = optics(w, fm, eu, fb, s)
    P, R0, K1, K2, B, _ = x0; tau = P * de_um * 1e-4 * me
    Te = 1 / (1 + tau + tau * tau / 2 + tau ** 3 / 6); u = md / (md + sd); T2 = Te * Te
    return T2 * R0 * (1 - u) / (1 + K1 * u + K2 * u * u) + B * (1 - T2) * (1 - u) ** 2

LO = np.array([0.01, 20.0, 0.002, 0.5]); HI = np.array([0.40, 150.0, 0.08, 1.0])
def fit(y, optics, mask, eu=0.9):
    best = None
    for st in ([0.05, 60, 0.02, 0.75], [0.2, 100, 0.01, 0.9], [0.02, 40, 0.05, 0.6]):
        r = least_squares(lambda q: (F0 + C * rho(optics, q[0], eu, q[1], q[2], q[3], nm[mask]) - y[mask]),
                          st, bounds=(LO, HI), x_scale=[0.1, 50, 0.03, 0.3])
        if best is None or r.cost < best.cost: best = r
    return best.x

full = np.ones(len(nm), bool); lo_band = (nm >= 400) & (nm <= 650)
out = ["# Validation against the NIST reference data set of human skin reflectance\n",
       "Data: P. Y. Barnes, D. Allen, B. K. Tsai, *Reference data set of human skin reflectance*, J. Res. NIST 122, 26 (2017), "
       "doi:10.6028/jres.122.026; 100 subjects, inner right forearm, 8/h directional-hemispherical reflectance factor "
       "(integrating sphere), mean of three scans, 3 nm. The data are NIST's (17 U.S.C. 105; https://www.nist.gov/open/license): "
       "here they are resampled to a 5 nm grid, 380-780 nm. The model is compared as `F0 + c rho` with F0 = 0.0278 (n = 1.4) and "
       f"c = {C:.3f} (MC normal over Lambertian incidence).\n"]
q = np.percentile(M, [0, 10, 50, 90, 100], axis=0)
mod_lo = F0 + C * rho(o.layers, 0.38, 0.9, 110, 0.02, 0.75); mod_hi = F0 + C * rho(o.layers, 0.01, 0.9, 20, 0.002, 0.75)
out.append("## 1. Parameter-free range\n\n| wavelength | measured min / p10 / median / p90 / max | model range (darkest preset to palest) |\n|---|---|---|")
for w in (450, 550, 650, 750):
    i = int(np.argmin(abs(nm - w)))
    out.append(f"| {w} nm | " + " / ".join(f"{v:.3f}" for v in q[:, i]) + f" | {mod_lo[i]:.3f} to {mod_hi[i]:.3f} |")
res = {}
for name, optics in (("shipped optics", o.layers), ("arXiv:2201.10695 optics", o.layers_paper)):
    P = np.array([fit(M[k], optics, full) for k in range(len(M))])
    E = np.array([F0 + C * rho(optics, p[0], 0.9, p[1], p[2], p[3]) - M[k] for k, p in enumerate(P)])
    Pe = np.array([fit(M[k], optics, lo_band) for k in range(len(M))])
    hi = nm > 650
    Ee = np.array([F0 + C * rho(optics, p[0], 0.9, p[1], p[2], p[3]) - M[k] for k, p in enumerate(Pe)])[:, hi]
    res[name] = (P, E, Ee, Pe)
out.append("\n## 2. Per-subject fit, 380-780 nm, 4 free parameters (eumelanin share fixed at 0.9)\n\n| optics | RMS (median / max over subjects) | mean abs | max abs error | subjects with RMS < 0.01 | at a bound |\n|---|---|---|---|---|---|")
for name, (P, E, Ee, Pe) in res.items():
    rms = np.sqrt((E ** 2).mean(1)); atb = (np.isclose(P, LO) | np.isclose(P, HI)).any(1).sum()
    out.append(f"| {name} | {np.median(rms):.4f} / {rms.max():.4f} | {np.abs(E).mean():.4f} | {np.abs(E).max():.4f} | {(rms < 0.01).sum()} of {len(rms)} | {atb} |")
out.append("\n## 3. Extrapolation: fit 400-650 nm, predict 655-780 nm\n\n| optics | RMS of the prediction (median / max over subjects) | mean signed error |\n|---|---|---|")
for name, (P, E, Ee, Pe) in res.items():
    r = np.sqrt((Ee ** 2).mean(1)); out.append(f"| {name} | {np.median(r):.4f} / {r.max():.4f} | {Ee.mean():+.4f} |")
out.append("\n## Recovered parameters (shipped optics): percentiles 5 / 50 / 95\n")
P = res["shipped optics"][0]
for n, k in (("melanin fraction", 0), ("epidermis um", 1), ("blood fraction", 2), ("oxygenation", 3)):
    out.append(f"- {n}: " + " / ".join(f"{v:.3g}" for v in np.percentile(P[:, k], [5, 50, 95])))
rms = np.sqrt((res["shipped optics"][1] ** 2).mean(1)); out.append(f"\nWorst subject (shipped optics): {int(rms.argmax()) + 1} RMS {rms.max():.4f}; parameters {np.round(P[int(rms.argmax())], 3).tolist()}")
pathlib.Path(o.HERE / "reports" / "validate_nist.md").write_text("\n".join(out) + "\n")
np.savez(o.HERE / "data" / "nist" / "fit_params.npz", shipped=res["shipped optics"][0], paper=res["arXiv:2201.10695 optics"][0])
print("\n".join(out))
