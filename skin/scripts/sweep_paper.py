#!/usr/bin/env python3
"""MC sweep under the optics and parameter ranges of arXiv:2201.10695 (Table 1/2, Sec. 3.1, 3.3):
melanin cubic in [0.002, 0.43], blood quartic in [0.001, 0.30], epidermis 10-250 um, oxygenation 0-1,
single scattering law, g(lambda), n = 1.40 in both layers (needs mc/skin_mc_paper = -DN_DER=1.40).
Output data/mc_paper.npz with the same layout as mc_sweep.npz."""
import argparse, pathlib, subprocess, sys
import numpy as np
from scipy.stats import qmc
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_optics as o

ap = argparse.ArgumentParser()
ap.add_argument("--points", type=int, default=256); ap.add_argument("--photons", type=int, default=20000)
ap.add_argument("--threads", type=int, default=16); ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--out", default=None)
ap.add_argument("--faithful", action="store_true",
                help="flatland walk started inside (mc/skin_mc2d), bilirubin and beta-carotene, the paper's full ranges")
a = ap.parse_args()
a.out = a.out or str(o.HERE / "data" / ("mc_paper2.npz" if a.faithful else "mc_paper.npz"))
s = qmc.Sobol(5, seed=a.seed).random(a.points)
if a.faithful:   # Table 1: Vm, Vb, phi in [0.001, 1], melanin cubic, blood quartic (Sec. 3.3)
    p = np.stack([0.001 + 0.999 * s[:, 0] ** 3, 0.001 + 0.999 * s[:, 1], (10 + 240 * s[:, 2]) * 1e-4,
                  0.001 + 0.999 * s[:, 3] ** 4, 1.0 - (0.001 + 0.999 * s[:, 4])], axis=1)
else:
    p = np.stack([0.002 + 0.428 * s[:, 0] ** 3, s[:, 1], (10 + 240 * s[:, 2]) * 1e-4,
                  0.001 + 0.299 * s[:, 3] ** 4, s[:, 4]], axis=1)
optics = o.layers_paper2 if a.faithful else o.layers_paper
g = o.paper_g(o.WL)
lines = []
for fm, eu, de, fb, sat in p:
    me, se, md, sd = optics(o.WL, fm, eu, fb, sat)
    for i in range(len(o.WL)):
        lines.append(f"{me[i]:.6g} {se[i]:.6g} {md[i]:.6g} {sd[i]:.6g} {de:.6g} {g[i]:.4f} {g[i]:.4f}")
r = subprocess.run([str(o.HERE / "mc" / ("skin_mc2d" if a.faithful else "skin_mc_paper")), str(a.photons), str(a.seed), str(a.threads)],
                   input="\n".join(lines) + "\n", capture_output=True, text=True, check=True)
v = np.array([[float(x) for x in l.split()] for l in r.stdout.strip().splitlines()]); n = len(o.WL)
np.savez_compressed(a.out, params=p, wl=o.WL, Rn=v[:, 0].reshape(-1, n), Rl=v[:, 1].reshape(-1, n),
                    rbar=v[:, 2].reshape(-1, n), photons=a.photons)
print("wrote", a.out, v.shape)
