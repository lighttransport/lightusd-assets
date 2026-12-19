#!/usr/bin/env python3
"""MC sweep under the optics and parameter ranges of arXiv:2201.10695 (Table 1/2, Sec. 3.1, 3.3):
melanin cubic in [0.002, 0.43], blood quartic in [0.001, 0.30], epidermis 10-250 um, oxygenation 0-1,
single scattering law, g(lambda), n = 1.40 in both layers (needs mc/skin_mc_paper = -DN_DER=1.40).
The above describes the default 3D mode. --faithful uses the full Table 1 ranges,
an internal 2D diffuse estimator and data/mc_flat.npz. See README for variants."""
from functools import partial
import argparse, pathlib, subprocess, sys
import numpy as np
from scipy.stats import qmc
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_optics as o

ap = argparse.ArgumentParser()
ap.add_argument("--points", type=int, default=256); ap.add_argument("--photons", type=int, default=None)
ap.add_argument("--threads", type=int, default=16); ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--out", default=None)
ap.add_argument("--faithful", action="store_true",
                help="flatland walk started inside (mc/skin_mc2d), bilirubin and beta-carotene, the paper's full ranges")
ap.add_argument("--paper-resolution", action="store_true", help="flatland, 10 nm, one million packets per wavelength")
ap.add_argument("--legacy", action="store_true", help="historical minor pigment convention (flatland only)")
a = ap.parse_args()
if a.paper_resolution:
    a.faithful = True
    if a.photons not in (None, 1000000):
        ap.error("--paper-resolution requires one million photons")
    a.photons = 1000000
if a.photons is None:
    a.photons = 20000
if min(a.threads, a.points, a.photons) < 1 or (a.legacy and not a.faithful):
    ap.error("positive counts required, --legacy requires flatland")
wl = np.arange(380., 781., 10.) if a.paper_resolution else o.WL
if a.faithful and not a.out:
    name = "mc_flat" + ("_legacy" if a.legacy else "") + ("_full" if a.paper_resolution else "")
    a.out = str(o.HERE / "data" / (name + ".npz"))
a.out = a.out or str(o.HERE / "data" / "mc_paper.npz")
s = qmc.Sobol(5, seed=a.seed).random(a.points)
if a.faithful:   # Table 1: Vm, Vb, phi in [0.001, 1], melanin cubic, blood quartic (Sec. 3.3)
    p = np.stack([0.001 + 0.999 * s[:, 0] ** 3, 0.001 + 0.999 * s[:, 1], (10 + 240 * s[:, 2]) * 1e-4,
                  0.001 + 0.999 * s[:, 3] ** 4, 1.0 - (0.001 + 0.999 * s[:, 4])], axis=1)
else:
    p = np.stack([0.002 + 0.428 * s[:, 0] ** 3, s[:, 1], (10 + 240 * s[:, 2]) * 1e-4,
                  0.001 + 0.299 * s[:, 3] ** 4, s[:, 4]], axis=1)
optics = partial(o.layers_paper2, legacy=a.legacy) if a.faithful else o.layers_paper
g = o.paper_g(wl)
lines = []
for fm, eu, de, fb, sat in p:
    me, se, md, sd = optics(wl, fm, eu, fb, sat)
    for i in range(len(wl)):
        lines.append(f"{me[i]:.6g} {se[i]:.6g} {md[i]:.6g} {sd[i]:.6g} {de:.6g} {g[i]:.4f} {g[i]:.4f}")
r = subprocess.run([str(o.HERE / "mc" / ("skin_mc2d" if a.faithful else "skin_mc_paper")), str(a.photons), str(a.seed), str(a.threads)],
                   input="\n".join(lines) + "\n", capture_output=True, text=True, check=True)
v = np.array([[float(x) for x in l.split()] for l in r.stdout.strip().splitlines()]); n = len(wl)
if v.shape != (len(p) * n, 1 if a.faithful else 3):
    raise ValueError("unexpected simulator output, rebuild the MC executable")
fields = (dict(diffuse=v[:, 0].reshape(-1, n), legacy=a.legacy) if a.faithful else
          dict(Rn=v[:, 0].reshape(-1, n), Rl=v[:, 1].reshape(-1, n), rbar=v[:, 2].reshape(-1, n)))
np.savez_compressed(a.out, params=p, wl=wl, photons=a.photons, seed=a.seed, threads=a.threads, **fields)
print("wrote", a.out, v.shape)
