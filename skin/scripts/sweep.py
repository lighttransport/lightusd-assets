#!/usr/bin/env python3
"""Sobol sweep of the skin parameters through the two-layer MC.

usage: sweep.py [--points 512] [--photons 20000] [--threads 16] [--seed 1] [--out data/mc_sweep.npz] [--smoke]
Parameters: melanin volume fraction fm, eumelanin share eu, epidermis thickness de [cm],
dermal blood volume fraction fb, oxygen saturation S.
"""
import argparse, pathlib, subprocess, sys
import numpy as np
from scipy.stats import qmc
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_optics as o

LO = np.array([0.01, 0.0, 20e-4, 0.002, 0.5])
HI = np.array([0.40, 1.0, 150e-4, 0.08, 1.0])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--points", type=int, default=512); ap.add_argument("--photons", type=int, default=20000)
    ap.add_argument("--threads", type=int, default=16); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=str(o.HERE / "data" / "mc_sweep.npz")); ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    if a.smoke: a.points, a.photons = 4, 2000
    p = LO + qmc.Sobol(5, seed=a.seed).random(a.points) * (HI - LO)
    lines = []
    for fm, eu, de, fb, s in p:
        me, se, md, sd = o.layers(o.WL, fm, eu, fb, s)
        for i in range(len(o.WL)): lines.append(f"{me[i]:.6g} {se[i]:.6g} {md[i]:.6g} {sd[i]:.6g} {de:.6g} 0.8 0.8")
    exe = o.HERE / "mc" / "skin_mc"
    r = subprocess.run([str(exe), str(a.photons), str(a.seed), str(a.threads)], input="\n".join(lines) + "\n",
                       capture_output=True, text=True, check=True)
    v = np.array([[float(x) for x in l.split()] for l in r.stdout.strip().splitlines()])
    n = len(o.WL)
    np.savez_compressed(a.out, params=p, wl=o.WL, Rn=v[:, 0].reshape(-1, n), Rl=v[:, 1].reshape(-1, n),
                        rbar=v[:, 2].reshape(-1, n), photons=a.photons)
    print("wrote", a.out, v.shape)

if __name__ == "__main__": main()
