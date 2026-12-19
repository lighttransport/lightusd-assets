#!/usr/bin/env python3
"""Ranks the skin model (calibration v3) against the model of arXiv:2201.10695 on measured skin with no
closed form in between: each model's own Monte Carlo is fitted directly to NIST test subjects (common random
numbers, finite-difference least squares), melanin, epidermis thickness, blood and oxygenation free.
  paper: flatland walk (mc/skin_mc2d), its optics (layers_paper2, g(lambda)), measured = F0 + (1 - F0) A
  ours:  3D two-layer MC (mc/skin_mcn) at the calibrated optics with packaging, measured = F0 + c R_lambert
usage: rank_models_mc.py [subjects] [packets]. Writes reports/rank_models_mc_decadic.md."""
import csv, json, pathlib, subprocess, sys, time
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_optics as o
NS = int(sys.argv[1]) if len(sys.argv) > 1 else 8; PH = int(sys.argv[2]) if len(sys.argv) > 2 else 4000
cal = json.loads((o.HERE / "model" / "skin_calibration.json").read_text())
rows = list(csv.reader(open(o.HERE / "data" / "nist" / "skinrefl_v3.csv", encoding="latin-1")))
h = next(i for i, r in enumerate(rows) if r and r[0] == "Wavelength (nm)")
body = np.array([[float(v) for v in r[:401]] for r in rows[h + 1:] if r and r[0].replace(".", "").isdigit()])
WL = o.WL; F0 = cal["F0"]

def run(exe, lines, col):
    r = subprocess.run([str(o.HERE / "mc" / exe), str(PH), "13", "16"], input="\n".join(lines) + "\n",
                       capture_output=True, text=True, check=True)
    return np.array([float(l.split()[col]) for l in r.stdout.split("\n") if l])

def paper(q):
    fm, de, fb, s = q; me, se, md, sd = o.layers_paper2(WL, fm, 0.9, fb, s); g = o.paper_g(WL)
    A = run("skin_mc2d", [f"{me[i]:.6g} {se[i]:.6g} {md[i]:.6g} {sd[i]:.6g} {de * 1e-4:.6g} {g[i]:.4f} {g[i]:.4f}" for i in range(len(WL))], 0)
    return F0 + (1 - F0) * A

def ours(q):
    fm, de, fb, s = q; me, se, md, sd = o.layers_cal(WL, fm, cal["eumelanin_share"], fb, s, cal["kb"], cal["ad"], cal["vd"])
    R = run("skin_mcn", [f"2 {me[i]:.6g} {se[i]:.6g} 0.8 1.40 {de * 1e-4:.6g} {md[i]:.6g} {sd[i]:.6g} 0.8 1.38 0" for i in range(len(WL))], 1)
    return F0 + cal["C"] * R

MODELS = {"arXiv:2201.10695": (paper, np.array([0.001, 10.0, 0.001, 0.0]), np.array([1.0, 250.0, 1.0, 0.999])),
          "ours (v3)": (ours, np.array([0.002, 10.0, 0.002, 0.5]), np.array([0.40, 150.0, 0.08, 1.0]))}
def fit(f, lo, hi, y):
    zq = lambda z: lo + (hi - lo) / (1 + np.exp(-z))
    r = least_squares(lambda z: f(zq(z)) - y, np.array([-2.5, 0.0, -2.0, 0.5]), diff_step=0.05, max_nfev=25)
    return zq(r.x), r.fun
ids = cal["test"][:NS]; out = [f"# Direct MC fits to measured skin: arXiv:2201.10695 against the shipped model ({NS} NIST test subjects, {PH} packets)\n",
       "Minor pigment extinction uses ln(10). Each model's own Monte Carlo (no closed form) is fitted per subject; RMS over 21 wavelengths, 380-780 nm.\n",
       "| subject | " + " | ".join(f"{k} RMS" for k in MODELS) + " | " + " | ".join(f"{k} err 420" for k in MODELS) + " |", "|---|" + "---|" * 2 * len(MODELS)]
agg = {k: [] for k in MODELS}; t0 = time.time()
for k in ids:
    y = np.interp(WL, body[:, 0], body[:, 4 + 4 * k]); r1, r2 = [], []
    for name, (f, lo, hi) in MODELS.items():
        q, e = fit(f, lo, hi, y); agg[name].append(e); r1.append(f"{np.sqrt((e ** 2).mean()):.4f}"); r2.append(f"{e[2]:+.3f}")
    out.append(f"| {k} | " + " | ".join(r1 + r2) + " |"); print(out[-1], f"{time.time() - t0:.0f}s", flush=True)
for name, E in agg.items():
    E = np.array(E); rms = np.sqrt((E ** 2).mean(1))
    out.append(f"\n{name}: per-subject RMS median {np.median(rms):.4f}, max {rms.max():.4f}; mean error (nm: err) "
               + ", ".join(f"{int(w)}: {e:+.3f}" for w, e in zip(WL[::2], E.mean(0)[::2])))
(o.HERE / "reports" / "rank_models_mc_decadic.md").write_text("\n".join(out) + "\n"); print("\n".join(out[-2:]))
