#!/usr/bin/env python3
"""CIEDE2000 of the calibrated skin model on the NIST test half, under D65, A, F2, F11, against the
measured spectra; and the same for an RGB renderer (the D65 colour of the measured spectrum, relit per
channel by the illuminant's white, the "RGB product" of the EXT-004 benchmark).
usage: colour_nist.py <lightrt>/examples/mtlxrender   (after calibrate_nist.py). Writes reports/colour_nist.md."""
import csv, json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_model as m, skin_optics as o, skin_colour as c

cmf, ill = c.load(sys.argv[1])
cal = json.loads((o.HERE / "model" / "skin_calibration.json").read_text())
x = np.array(json.loads((o.HERE / "model" / "skin_coeffs.json").read_text())["values"])
fit = np.load(o.HERE / "data" / "nist" / "calib_fit.npz"); P, ids = fit["test_params"], fit["test_ids"]
rows = list(csv.reader(open(o.HERE / "data" / "nist" / "skinrefl_v3.csv", encoding="latin-1")))
h = next(i for i, r in enumerate(rows) if r and r[0] == "Wavelength (nm)")
body = np.array([[float(v) for v in r[:401]] for r in rows[h + 1:] if r and r[0].replace(".", "").isdigit()])
nm = c.NM
meas = np.stack([np.interp(nm, body[:, 0], body[:, 4 + 4 * int(k)]) for k in ids])
model = np.stack([cal["F0"] + cal["C"] * m.rho(x, nm, q[0], cal["eumelanin_share"], q[1] * 1e-4, q[2], q[3], cal["kb"], cal["ad"], cal.get("vd", 0.0)) for q in P])
d65 = c.Obs(cmf, ill["D65"]); toRGB = lambda X: c.M_XYZ_TO_RGB @ X; toXYZ = lambda R: np.linalg.solve(c.M_XYZ_TO_RGB, R)
out = ["# Colour error on the NIST test half (50 subjects)\n",
       "CIEDE2000 against the measured spectrum (5 nm, 380-780 nm, CIE 1931 2 degree, Lab relative to the illuminant's white). "
       "Spectral: the calibrated model with each subject's fitted parameters. RGB product: the measured spectrum's linear sRGB "
       "under D65, multiplied per channel by the linear sRGB of the illuminant's white (exact under D65).\n",
       "| illuminant | spectral model: mean / p90 / max | RGB product: mean / p90 / max |", "|---|---|---|"]
for name in ("D65", "D50", "A", "F2", "F11"):
    ob = c.Obs(cmf, ill[name]); wrgb = toRGB(ob.white) / toRGB(d65.white)
    e_s = [c.de2000(ob.lab(ob.xyz(a)), ob.lab(ob.xyz(b))) for a, b in zip(meas, model)]
    e_r = [c.de2000(ob.lab(ob.xyz(a)), ob.lab(toXYZ(toRGB(d65.xyz(a)) * wrgb))) for a in meas]
    f = lambda e: f"{np.mean(e):.2f} / {np.percentile(e, 90):.2f} / {np.max(e):.2f}"
    out.append(f"| {name} | {f(e_s)} | {f(e_r)} |")
(o.HERE / "reports" / "colour_nist.md").write_text("\n".join(out) + "\n"); print("\n".join(out))
