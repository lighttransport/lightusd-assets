#!/usr/bin/env python3
"""Eccentricity correction for LightHairBSDF. fiber_mc lobe energies of elliptical fibers (aspect b, orientation
uniform, no scatterers) at equal cross-section area (absorption per equal-area radius, so a fiber of aspect b
holds as much pigment as the round one), fitted by a raised internal Fresnel in Chiang's series:
    f2 = f + kappa (1 - b)^q (1 + r sin^2 theta) (1 - f), capped at 1
                                           (internal reflections happen at steeper angles in an ellipse,
                                            more so for inclined light)
    R = f, TT = (1 - f)(1 - f2) t, TRT = (1 - f) f2 (1 - f2) t^2, TRRT+ = (1 - f) f2^2 (1 - f2) t^3 / (1 - f2 t).
With b = 1 this is chiang_hair_bsdf's attenuation. The sum is f + (1 - f)(1 - f2) t / (1 - f2 t) <= 1 for
f2, t in [0, 1] (Lean HairSpec.LightHair.ellipse_energy). Writes model/ellipse_coeffs.json, reports/fit_ellipse.md."""
import json, pathlib, subprocess, sys
import numpy as np
from scipy.optimize import least_squares
HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
import hair_optics as ho
MC = str(HERE / "mc" / "fiber_mc")
SIG = [0.02, 0.1, 0.3, 0.6, 1.0, 2.0]; TH = [0, 20, 40, 60]; B = [1.0, 0.9, 0.8, 0.7, 0.6]
CASES = [(s, th) for s in SIG for th in TH]
def run(b):
    inp = "".join(f"{s / np.sqrt(b)} 0 0 0 0 0 {th}\n" for s, th in CASES)   # per equal-area radius
    out = subprocess.run([MC, "300000", "3", "8", "0", str(b)], input=inp, capture_output=True, text=True, check=True).stdout
    return np.array([[float(v) for v in l.split()[:4]] for l in out.strip().split("\n")])
E = {b: run(b) for b in B}
H = np.linspace(-1, 1, 2001); W = np.full(H.size, 1.0); W[0] = W[-1] = 0.5; W /= W.sum()
PS = {(s, th): ho.passes(H, np.radians(th), s, 0, 0, 0, 0)[:3] for s, th in CASES}
def model(x, b, s, th):
    kap, q, rr = x
    f, t0, t = PS[(s, th)]
    f2 = np.minimum(1.0, f + kap * (1 - b) ** q * (1 + rr * np.sin(np.radians(th)) ** 2) * (1 - f))
    d = 1 - f2 * t
    A = np.stack([f, (1 - f) * (1 - f2) * t, (1 - f) * f2 * (1 - f2) * t ** 2,
                  np.where(d > 0, (1 - f) * f2 ** 2 * (1 - f2) * t ** 3 / np.where(d > 0, d, 1), 0)])
    return (A * W).sum(1)
def res(x): return np.concatenate([model(x, b, s, th) - E[b][i] for b in B[1:] for i, (s, th) in enumerate(CASES)])
x = least_squares(res, [0.5, 1.0, 0.5], bounds=([0, 0.3, 0], [3, 4, 10])).x
def err(fn): return np.array([fn(b, s, th) - E[b][i] for b in B for i, (s, th) in enumerate(CASES)])
er = err(lambda b, s, th: model([0, 1, 0], b, s, th)); ec = err(lambda b, s, th: model(x, b, s, th))
out = ["# Eccentricity correction: fit\n",
       f"fiber_mc, 3e5 photons, absorption per equal-area radius {SIG}, inclination {TH} degrees, aspect {B} "
       "(orientation uniform, equal cross-section area).\n",
       f"f2 = min(1, f + kappa (1 - b)^q (1 + r sin^2 theta) (1 - f)), kappa = {x[0]:.4f}, q = {x[1]:.4f}, r = {x[2]:.4f}.\n",
       "| lobe | round fiber (chiang) RMS / max | with the correction RMS / max |", "|---|---|---|"]
for j, n in enumerate(["R", "TT", "TRT", "TRRT+"]):
    out.append(f"| {n} | {np.sqrt((er[:, j] ** 2).mean()):.4f} / {np.abs(er[:, j]).max():.4f} | "
               f"{np.sqrt((ec[:, j] ** 2).mean()):.4f} / {np.abs(ec[:, j]).max():.4f} |")
tr, tc = er.sum(1), ec.sum(1)
out += ["", f"Total energy: round-fiber error RMS {np.sqrt((tr ** 2).mean()):.4f}, corrected {np.sqrt((tc ** 2).mean()):.4f}. "
        "At b = 1 the correction is zero (the b = 1 rows measure the MC noise and the h quadrature: "
        f"RMS {np.sqrt((ec[:len(CASES)] ** 2).mean()):.4f})."]
(HERE / "model" / "ellipse_coeffs.json").write_text(json.dumps(dict(kappa=x[0], q=x[1], r=x[2]), indent=1))
(HERE / "reports" / "fit_ellipse.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
