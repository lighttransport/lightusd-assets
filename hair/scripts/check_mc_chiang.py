#!/usr/bin/env python3
"""The fiber MC without scatterers against Chiang's lobes averaged over the offset h (hair_optics.h_average).
Differences come from MC noise and from Chiang's Fresnel argument cos(theta_o) cos(gamma_o) (the MC uses the
true 3D incidence angle). Writes reports/mc_vs_chiang.md."""
import pathlib, subprocess, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import hair_optics as o
HERE = pathlib.Path(__file__).resolve().parents[1]
cases = [(sa, th) for sa in (0.0, 0.1, 0.5, 2.0) for th in (0.0, 30.0, 60.0)]
inp = "".join(f"{sa} 0 0 0 0 0 {th}\n" for sa, th in cases)
r = subprocess.run([str(HERE / "mc" / "fiber_mc"), "1000000", "3", "16"], input=inp, capture_output=True, text=True, check=True)
out = ["# Fiber MC (no scatterers) against Chiang's lobes averaged over h\n", "1e6 photons per case.\n",
       "| sigma_a | theta_i | MC R TT TRT TRRT+ | Chiang R TT TRT TRRT+ | max abs diff |", "|---|---|---|---|---|"]
worst = 0
for (sa, th), line in zip(cases, r.stdout.split("\n")):
    mc = np.array([float(x) for x in line.split()[:4]])
    an, _ = o.h_average(np.radians(th), sa)
    d = np.abs(mc - an).max(); worst = max(worst, d)
    out.append(f"| {sa} | {th:.0f} | {' '.join(f'{x:.4f}' for x in mc)} | {' '.join(f'{x:.4f}' for x in an)} | {d:.4f} |")
out.append(f"\nLargest difference {worst:.4f}.")
(HERE / "reports" / "mc_vs_chiang.md").write_text("\n".join(out) + "\n"); print("\n".join(out))
