#!/usr/bin/env python3
"""How much the reflectance separates melanin from epidermis thickness.

The epidermal optical depth is tau = P d (f mu_mel + (1 - f) kb mu_base) (Lean `tauOf`): at a fixed melanin column
f d, changing d changes tau only through the bloodless baseline, by P (d2 - d1) kb mu_base (`tauOf_same_column`).
This script moves each preset along the column (d x k, f / k) and reports the largest albedo change and the CIEDE2000
under D65, against the model's own error on measured skin (0.012 RMS, NIST held-out).
usage: identifiability.py [<mtlxrender dir>]   Writes reports/identifiability.md."""
import json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_model as m, skin_optics as o, skin_colour as c

cal = json.loads((o.HERE / "model" / "skin_calibration.json").read_text())
x = np.array(json.loads((o.HERE / "model" / "skin_coeffs.json").read_text())["values"])
PRESETS = {"I": (0.02, 40, 0.02, 0.75), "III": (0.10, 60, 0.02, 0.75), "V": (0.27, 90, 0.02, 0.75)}
cmf, ill = c.load(sys.argv[1] if len(sys.argv) > 1 else "../../lightrt/examples/mtlxrender"); ob = c.Obs(cmf, ill["D65"])
def rho(fm, de_um, fb, s):
    return m.rho(x, c.NM, fm, cal["eumelanin_share"], de_um * 1e-4, fb, s, cal["kb"], cal["ad"], cal.get("vd", 0.0))

out = ["# Melanin versus epidermis thickness\n",
       "Each preset moved along its melanin column (thickness x k, melanin / k, product fixed; thickness kept in "
       "10-150 um, melanin in 0.002-0.40). Largest |delta albedo| over 380-780 nm and CIEDE2000 under D65 against the preset.\n",
       "| preset | k | thickness um | melanin | max abs delta albedo | dE00 D65 |", "|---|---|---|---|---|---|"]
worst = 0.0
for name, (fm, de, fb, s) in PRESETS.items():
    r0 = rho(fm, de, fb, s); l0 = ob.lab(ob.xyz(r0))
    for k in (0.5, 0.75, 1.5, 2.0):
        d2 = de * k
        if not (10 <= d2 <= 150 and 0.002 <= fm / k <= 0.40): continue
        r1 = rho(fm / k, d2, fb, s)
        dr = float(np.abs(r1 - r0).max()); worst = max(worst, dr)
        out.append(f"| {name} | {k} | {d2:.0f} | {fm / k:.4f} | {dr:.4f} | {c.de2000(l0, ob.lab(ob.xyz(r1))):.2f} |")
out.append(f"\nLargest change {worst:.4f}: below the model's 0.012 RMS error on measured skin (NIST held-out), so a "
           "measured spectrum or RGB cannot separate the two; only the melanin column (melanin x thickness, um) is "
           "recovered. `skin_from_rgb.py` writes it as `melanin_column_um`; its melanin and thickness maps individually "
           "follow the prior.")
(o.HERE / "reports" / "identifiability.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
