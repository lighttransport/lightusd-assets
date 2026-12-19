#!/usr/bin/env python3
"""Sobol sweep of the fiber MC over what the closed form sees at one wavelength: cortex absorption sa_c, medulla
absorption (a share of sa_c: the medulla carries little melanin), medulla scattering and radius, cortex void
scattering (grey hair; zero in half the cases), anisotropy g and inclination. Writes data/mc_sweep.npz."""
import argparse, pathlib, subprocess
import numpy as np
from scipy.stats import qmc
HERE = pathlib.Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("--points", type=int, default=768); ap.add_argument("--photons", type=int, default=200000)
ap.add_argument("--threads", type=int, default=16); ap.add_argument("--seed", type=int, default=5)
ap.add_argument("--out", default=str(HERE / "data" / "mc_sweep.npz"))
a = ap.parse_args()
s = qmc.Sobol(7, seed=a.seed).random(a.points)
sa_c = 3.0 * s[:, 0] ** 2                       # 0-3 per radius, denser at light hair
sa_m = sa_c * 0.5 * s[:, 1]
mus_m = 100.0 * s[:, 2] ** 2
m = 0.5 * s[:, 3]
mus_c = np.where(s[:, 4] < 0.5, 0.0, 10.0 * ((s[:, 4] - 0.5) * 2) ** 2)
g = 0.8 * s[:, 5]
th = 70.0 * s[:, 6]
P = np.stack([sa_c, sa_m, mus_m, m, mus_c, g, th], 1)
inp = "".join(" ".join(f"{x:.6g}" for x in row) + "\n" for row in P)
r = subprocess.run([str(HERE / "mc" / "fiber_mc"), str(a.photons), str(a.seed), str(a.threads)],
                   input=inp, capture_output=True, text=True, check=True)
V = np.array([[float(x) for x in l.split()] for l in r.stdout.strip().split("\n")])
np.savez_compressed(a.out, params=P, E=V[:, :5], vS=V[:, 5], hS=V[:, 6:], photons=a.photons)
print("wrote", a.out, V.shape)
