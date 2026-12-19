#!/usr/bin/env python3
"""How far is skin's subsurface reflectance from a Lambert lobe? MC (skin_mcn, two layers, calibrated optics) of the
diffuse reflectance R(theta_i) for the presets at 450/550/650 nm, relative to the cosine-weighted (Lambert) average
that the albedo model is fitted to. A Lambert lobe has R(theta_i) / R_lambert = 1 for every angle.
Writes reports/angular_probe_homogeneous.md."""
import json, math, pathlib, subprocess, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_optics as o
cal = json.loads((o.HERE / "model" / "skin_calibration.json").read_text())
PRE = {"I": (0.02, 40, 0.02, 0.75), "III": (0.10, 60, 0.02, 0.75), "V": (0.27, 90, 0.02, 0.75)}
WL = np.array([450.0, 550.0, 650.0]); ANG = [0, 30, 50, 70, 85]
lines = []
for fm, de, fb, s in PRE.values():
    me, se, md, sd = o.layers_cal(WL, fm, cal["eumelanin_share"], fb, s, cal["kb"], cal["ad"])
    lines += [f"2 {me[i]:.6g} {se[i]:.6g} 0.8 1.40 {de * 1e-4:.6g} {md[i]:.6g} {sd[i]:.6g} 0.8 1.38 0" for i in range(3)]
R = {}
for a in ANG:
    r = subprocess.run([str(o.HERE / "mc" / "skin_mcn"), "100000", "5", "16", str(math.cos(math.radians(a)))],
                       input="\n".join(lines) + "\n", capture_output=True, text=True, check=True)
    R[a] = np.array([[float(x) for x in l.split()[:2]] for l in r.stdout.split("\n") if l])
out = ["# Angular dependence of skin's subsurface reflectance (MC, 100k photons)\n",
       "R(theta_i) / R_lambert per preset and wavelength; the albedo model is fitted to R_lambert, and the lobe is Lambert (ratio 1).\n",
       "| preset | nm | " + " | ".join(f"{a} deg" for a in ANG) + " |", "|---|---|" + "---|" * len(ANG)]
k = 0
for name in PRE:
    for w in WL:
        out.append(f"| {name} | {int(w)} | " + " | ".join(f"{R[a][k, 0] / R[a][k, 1]:.3f}" for a in ANG) + " |"); k += 1
(o.HERE / "reports" / "angular_probe_homogeneous.md").write_text("\n".join(out) + "\n"); print("\n".join(out))
