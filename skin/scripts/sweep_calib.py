#!/usr/bin/env python3
"""MC sweep for the recalibration: the five skin parameters plus two optics knobs,
kb (scale of the bloodless-tissue absorption in the dermis) and ad (dermal reduced scattering at 500 nm).
Writes data/mc_calib.npz: params columns fm, eu, de [cm], fb, S, kb, ad."""
import argparse, pathlib, subprocess, sys
import numpy as np
from scipy.stats import qmc
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_optics as o

ap = argparse.ArgumentParser()
ap.add_argument("--points", type=int, default=640); ap.add_argument("--photons", type=int, default=10000)
ap.add_argument("--threads", type=int, default=16); ap.add_argument("--seed", type=int, default=3)
ap.add_argument("--out", default=str(o.HERE / "data" / "mc_calib.npz"))
a = ap.parse_args()
LO = np.array([0.002, 0.0, 10e-4, 0.001, 0.5, 0.15, 30.0]); HI = np.array([0.40, 1.0, 150e-4, 0.08, 1.0, 1.2, 100.0])
s = qmc.Sobol(7, seed=a.seed).random(a.points); s[:, 0] = s[:, 0] ** 2   # denser at low melanin
p = LO + s * (HI - LO)
lines = []
for fm, eu, de, fb, sat, kb, ad in p:
    me, se, md, sd = o.layers_cal(o.WL, fm, eu, fb, sat, kb, ad)
    for i in range(len(o.WL)):
        lines.append(f"{me[i]:.6g} {se[i]:.6g} {md[i]:.6g} {sd[i]:.6g} {de:.6g} 0.8 0.8")
r = subprocess.run([str(o.HERE / "mc" / "skin_mc"), str(a.photons), str(a.seed), str(a.threads)],
                   input="\n".join(lines) + "\n", capture_output=True, text=True, check=True)
v = np.array([[float(x) for x in l.split()] for l in r.stdout.strip().splitlines()]); n = len(o.WL)
np.savez_compressed(a.out, params=p, wl=o.WL, Rn=v[:, 0].reshape(-1, n), Rl=v[:, 1].reshape(-1, n),
                    rbar=v[:, 2].reshape(-1, n), photons=a.photons)
print("wrote", a.out, v.shape)
