#!/usr/bin/env python3
"""Compare the shipped skin model (version 3, with the anchored angular kernel) with the model of
Aliaga, Hery, Xia (arXiv:2201.10695), simulated as the paper describes it (sweep_paper.py --faithful:
flatland walk started inside, its optics with bilirubin and beta-carotene, its parameter ranges).
Writes a report named after the input archive.

A. our closed form and constants, fed the paper's optics
B. the unclamped production formula (our constants and NIST-calibrated optics) at the same skin parameters
C. our closed form refitted to the paper's MC (how well the form captures the paper's model)
D. the paper's model (through C) fitted to the NIST test subjects, against our calibrated model
   (closed form and the shipped anchored kernel at roughness 0.3)"""
import argparse, csv, json, pathlib, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_model as m, skin_optics as o, skin_response as sr

from functools import partial
ap = argparse.ArgumentParser()
ap.add_argument("--input", type=pathlib.Path, default=o.HERE / "data" / "mc_flat.npz")
ap.add_argument("--report", type=pathlib.Path)
args = ap.parse_args()
d = np.load(args.input)
p, wl = d["params"], d["wl"]
if "diffuse" in d:
    R, legacy = d["diffuse"], bool(d["legacy"])
elif np.array_equal(d["Rn"], d["Rl"]) and not np.any(d["rbar"]):
    R, legacy = d["Rl"], True
else:
    ap.error("expected a flatland archive")
optics_ref = partial(o.layers_paper2, legacy=legacy)
convention = "legacy Eq. 1" if legacy else "decadic extinction converted with ln(10)"
report = args.report or o.HERE / "reports" / ("validate_" + args.input.stem + ".md")
x = np.array(json.loads((o.HERE / "model" / "skin_coeffs.json").read_text())["values"])
cal = json.loads((o.HERE / "model" / "skin_calibration.json").read_text())
def pred_opt(xc, optics, ids=range(len(p))):
    return np.array([m.rho_opt(xc, p[i, 2], *(lambda L: (L[0], L[2], L[3]))(optics(wl, p[i, 0], p[i, 1], p[i, 3], p[i, 4]))) for i in ids])
cal_opt = lambda nm, fm, eu, fb, s: o.layers_cal(nm, fm, eu, fb, s, cal["kb"], cal["ad"], cal.get("vd", 0.0))
inr = ((p[:, 0] >= 0.002) & (p[:, 0] <= 0.40) & (p[:, 2] >= 10e-4) & (p[:, 2] <= 150e-4) & (p[:, 3] >= 0.002) & (p[:, 3] <= 0.08) & (p[:, 4] >= 0.5))
def st(P, msk=slice(None)):
    e = (P - R)[msk]
    if not e.size: return "no samples"
    return f"{np.sqrt((e ** 2).mean()):.4f} / {np.abs(e).mean():.4f} / {np.abs(e).max():.4f}"
idx = np.random.default_rng(0).permutation(len(p)); tr, te = idx[: int(0.75 * len(p))], idx[int(0.75 * len(p)):]
fit = least_squares(lambda xc: (pred_opt(xc, optics_ref, tr) - R[tr]).ravel(), x, bounds=([0.2, 0.3, 0, 0, 0], [20, 1, 50, 200, 0.5]))
xc = fit.x
PA, PB, PC = pred_opt(x, optics_ref), pred_opt(x, cal_opt), pred_opt(xc, optics_ref)
eC = (PC - R)[te]
out = ["# The skin model against the model of arXiv:2201.10695\n",
       f"Reference: flatland MC as described in the paper (Sec. 3.2: 2D walk, 2D Henyey-Greenstein with g(lambda), start inside with a "
       f"Lambertian direction, n 1.4 in both layers, exit through Fresnel 1.4 -> 1), optics of Sec. 3.1 and Table 2 (eumelanin, "
       f"pheomelanin, haemoglobin with 2.303, bilirubin and beta-carotene using {convention}), {len(p)} points over the paper's ranges "
       f"(melanin cubic and blood quartic in [0.001, 1], epidermis 10-250 um, both ratios in [0.001, 1]), {int(d['photons'])} packets, {len(wl)} wavelengths. "
       f"{int(inr.sum())} points lie inside the shipped ranges. Errors are albedo units, RMS / mean abs / max.\n",
       "| case | all points | inside the shipped ranges |\n|---|---|---|",
       f"| A. shipped constants, paper optics | {st(PA)} | {st(PA, inr)} |",
       f"| B. unclamped formula (constants and NIST-calibrated optics) | {st(PB)} | {st(PB, inr)} |",
       f"| C. closed form refitted to the paper's MC (held-out quarter) | {np.sqrt((eC ** 2).mean()):.4f} / {np.abs(eC).mean():.4f} / {np.abs(eC).max():.4f} | {st(PC, te[inr[te]])} |",
       "\nConstants P R0 K1 K2 B: shipped " + ", ".join(f"{v:.4g}" for v in x) + "; refitted to the paper's model " + ", ".join(f"{v:.4g}" for v in xc),
       f"\nMean albedo by wavelength (every 4th of 380-780 nm): paper MC {np.round(R.mean(0)[::4], 3).tolist()}, shipped model at the same parameters {np.round(PB.mean(0)[::4], 3).tolist()}"]
# D: NIST test half, the paper's model (closed form C) against ours
rows = list(csv.reader(open(o.HERE / "data" / "nist" / "skinrefl_v3.csv", encoding="latin-1")))
h = next(i for i, r in enumerate(rows) if r and r[0] == "Wavelength (nm)")
body = np.array([[float(c) for c in r[:401]] for r in rows[h + 1:] if r and r[0].replace(".", "").isdigit()])
nm = np.arange(380.0, 781.0, 5.0); TE = cal["test"]
M = np.stack([np.interp(nm, body[:, 0], body[:, 4 + 4 * k]) for k in TE]); F0 = cal["F0"]
LO = np.array([0.001, 10.0, 0.001, 0.0]); HI = np.array([1.0, 250.0, 1.0, 0.999])
def paper_meas(q, w=nm):   # the paper's albedo starts inside: the sphere sees F0 + (1 - F0) a
    me, _, md, sd = optics_ref(w, q[0], 0.9, q[2], q[3]); return F0 + (1 - F0) * m.rho_opt(xc, q[1] * 1e-4, me, md, sd)
def fitq(y):
    best = None
    for s0 in ([0.02, 50, 0.01, 0.8], [0.15, 120, 0.03, 0.6], [0.005, 20, 0.05, 0.95]):
        r = least_squares(lambda q: paper_meas(q) - y, s0, bounds=(LO, HI), x_scale=[0.05, 50, 0.02, 0.2])
        if best is None or r.cost < best.cost: best = r
    return np.sqrt(2 * best.cost / len(nm))
rp = np.array([fitq(y) for y in M])
# The shipped normal-incidence kernel: anchored skin lobe plus front-surface F0, at the
# material default specular roughness 0.3. Without the reciprocal exit cap the lobe is
# F0 + C rho (the closed form in calibrate_nist.md); the cap is kept in the fit.
ROUGH = 0.3
RESPONSE = json.loads((sr.MODEL / "skin_response.json").read_text())
ANGULAR = np.array(RESPONSE["angular"])
NG = sr.normal_gain()
INCOMING = (np.arange(256) + 0.5) / 256
QUAD = 2 * INCOMING / 256
TIN = sr.through(INCOMING, ROUGH, 1.0)
T1 = float(sr.through(1.0, ROUGH, 1.0))
CAP = np.minimum(T1, TIN)
XIN = 1 - INCOMING
BASIS = np.vstack([1 - XIN**2, XIN**2 - XIN**4, XIN**4 - XIN**10, XIN**10])
_J = int(np.clip(np.searchsorted(sr.KNOTS, ROUGH) - 1, 0, 2))
_T = float(np.clip((ROUGH - sr.KNOTS[_J]) / (sr.KNOTS[_J + 1] - sr.KNOTS[_J]), 0, 1))
COEFF = (1 - _T) * ANGULAR[_J] + _T * ANGULAR[_J + 1]
DCOEF = np.array([1 / 10, 17 / 330, 1 / 66])
SLO = np.array([0.002, 10.0, 0.002, 0.5]); SHI = np.array([0.40, 150.0, 0.08, 1.0])
def shipped_meas(q, w=nm):
    me, _, md, sd = o.layers_cal(w, q[0], cal["eumelanin_share"], q[2], q[3], cal["kb"], cal["ad"], cal["vd"])
    P, R0, K1, K2, B = x[:5]
    tau = me * q[1] * 1e-4 * P
    Te = 1 / (1 + tau + tau * tau / 2 + tau**3 / 6)
    T2 = Te * Te
    v = np.sqrt(md / (md + sd))
    rd = R0 * (1 - v) / (1 + K1 * v + K2 * v * v)
    rho = T2 * rd + B * (1 - T2) * (1 - v) ** 2
    share = np.where(rho > 0, np.clip(T2 * rd / rho, 0, 1), 0.0)
    z = np.vstack([np.ones_like(rho), share, v, tau / (1 + tau)])
    weights = np.clip(COEFF @ z, 0.01, 3.5)
    den = 5 / 6 + DCOEF @ weights
    num = np.vstack([np.ones_like(rho), weights]).T @ BASIS
    scale = T1 * rho * NG
    lobe = (np.minimum(CAP[None, :], scale[:, None] * (num / den[:, None])) * QUAD[None, :]).sum(axis=1)
    return F0 + lobe
def fit_shipped(y):
    best = None
    for s0 in ([0.02, 50, 0.01, 0.8], [0.15, 90, 0.02, 0.7], [0.005, 30, 0.04, 0.95]):
        r = least_squares(lambda q: shipped_meas(q) - y, s0, bounds=(SLO, SHI), x_scale=[0.05, 40, 0.02, 0.2])
        if best is None or r.cost < best.cost: best = r
    return np.sqrt(2 * best.cost / len(nm))
rs = np.array([fit_shipped(y) for y in M])
out += ["\n## D. Fit to measured skin (NIST test half, 50 subjects, eumelanin ratio 0.9, oxygenation free in [0, 0.999])\n",
        "| model | per-subject RMS median / p90 / max |\n|---|---|",
        f"| arXiv:2201.10695 model (through the refitted closed form C) | {np.median(rp):.4f} / {np.percentile(rp, 90):.4f} / {rp.max():.4f} |",
        f"| shipped model v3, anchored kernel at roughness {ROUGH:g} (this run) | {np.median(rs):.4f} / {np.percentile(rs, 90):.4f} / {rs.max():.4f} |",
        "| shipped model v3, closed form F0 + C rho (from `calibrate_nist.md`) | 0.0123 / 0.0186 / 0.0232 |",
        "| shipped model v2 (homogeneous blood) | 0.0250 / 0.0296 / 0.0323 |"]
report.write_text("\n".join(out) + "\n")
print("\n".join(out))
