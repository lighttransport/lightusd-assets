#!/usr/bin/env python3
"""Closed-loop check of RGB -> skin parameters -> spectrum on the NIST test half (the subjects the optics and
the prior never saw). Each measured spectrum is turned into a white-balanced RGB (CIE observer as linear sRGB,
and a Canon 5D Mark II from PhysLight) under D65, inverted, and the recovered spectrum compared with the measured one:
spectral RMS, CIEDE2000 under D65/D50/A/F2/F11, and the recovered melanin and blood against the full-spectrum fits.
Baselines from the same RGB: the RGB product (relight per channel) and EXT-004's generic uplift (SP_UPLIFT, cosine-8).
usage: validate_rgb.py <lightrt>/examples/mtlxrender <lightusd-assets>/physlight. Writes reports/validate_rgb.md."""
import csv, json, pathlib, re, sys, time
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_invert as si, skin_colour as c

mr, pl = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
cmf, ill = c.load(mr)
cal = json.loads((si.HERE / "model" / "skin_calibration.json").read_text())
rows = list(csv.reader(open(si.HERE / "data" / "nist" / "skinrefl_v3.csv", encoding="latin-1")))
h = next(i for i, r in enumerate(rows) if r and r[0] == "Wavelength (nm)")
body = np.array([[float(v) for v in r[:401]] for r in rows[h + 1:] if r and r[0].replace(".", "").isdigit()])
TE = cal["test"]; meas = np.stack([np.interp(si.NM, body[:, 0], body[:, 4 + 4 * k]) for k in TE])
fitp = np.load(si.HERE / "data" / "nist" / "calib_fit.npz")["test_params"]

t = (mr / "spectral_tables.inc").read_text()
UP = np.array([[float(v.rstrip("f")) for v in row.split(",") if v.strip()] for row in
               re.findall(r"\{([^{}]*)\}", t[t.index("SP_UPLIFT[8][3]"):t.index("};", t.index("SP_UPLIFT[8][3]"))])])
basis = np.cos(np.arange(8)[:, None] * np.pi * (si.NM[None, :] - 380) / 400)
uplift = lambda rgb: np.clip((rgb @ UP.T) @ basis, 0, 1)

def camera_from_usda(path):
    s = pathlib.Path(path).read_text(); ch = re.findall(r"float2\[\] wavelength:sensitivity = \[([^\]]*)\]", s)[:3]
    S = []
    for body_ in ch:
        pts = np.array([[float(a), float(b)] for a, b in re.findall(r"\(([\d.]+), ([\d.eE+-]+)\)", body_)])
        S.append(np.interp(si.NM, pts[:, 0], pts[:, 1], left=0, right=0))
    return np.stack(S, 1)

skin = si.Skin(cal["F0"], cal["C"]); prior = si.load_prior()
obs = {"CIE observer (linear sRGB)": si.srgb_observer(cmf), "Canon 5D Mark II (PhysLight)": camera_from_usda(pl / "usd" / "camera_Canon_5DMarkII.usda")}
out = ["# RGB -> skin parameters -> spectrum, closed loop on the NIST test half (50 subjects)\n",
       "Each measured spectrum (8/h, includes the surface reflection F0) gives a white-balanced RGB under D65; the inversion "
       "fits melanin, epidermis thickness, blood and oxygenation (prior from the training half) to that RGB and returns the "
       "model spectrum F0 + c rho. 'Skin + smooth residual' adds the smoothest spectrum (cosine-8) that removes the RGB residual in "
       "the input's own RGB space (camera or observer), so the input RGB is reproduced exactly. Baselines from the same D65 RGB (CIE-observer RGB for both): the RGB product, and EXT-004's "
       "generic uplift (smoothest cosine-8 spectrum of that colour). In the camera section the baselines still start from the "
       "observer RGB of the measured spectrum, which a camera pipeline does not have: there they are an upper bound. CIEDE2000 mean / p90 / max against the measured spectrum.\n"]
d65 = c.Obs(cmf, ill["D65"]); M = np.array([[3.2404542, -1.5371385, -0.4985314], [-0.9692660, 1.8760108, 0.0415560], [0.0556434, -0.2040259, 1.0572252]])
for name, S in obs.items():
    cam = si.Camera(S, ill["D65"]); rgb = cam.rgb(meas)
    t0 = time.time(); inv = si.Inverter(skin, cam, prior); q, spec, hyb = si.invert_exact(inv, rgb); dt = time.time() - t0
    res = np.sqrt(((cam.rgb(spec) - rgb) ** 2).mean(1))
    rms = np.sqrt(((spec - meas) ** 2).mean(1))
    out += [f"## {name}\n", f"RGB residual after inversion: median {np.median(res):.4f}, max {res.max():.4f}; "
            f"{dt / len(rgb) * 1e3:.1f} ms per pixel (numpy, unbatched cost). Spectral RMS of the recovered spectrum: "
            f"median {np.median(rms):.4f}, max {rms.max():.4f} (full-spectrum fit, calibrate_nist.md: 0.012 / 0.023).\n",
            "| illuminant | skin inversion | skin + smooth residual | generic uplift | RGB product |", "|---|---|---|---|---|"]
    srgb = (M @ np.stack([d65.xyz(a) for a in meas]).T).T   # observer RGB for the baselines
    up = uplift(srgb)
    for L in ("D65", "D50", "A", "F2", "F11"):
        ob = c.Obs(cmf, ill[L]); wr = (M @ ob.white) / (M @ d65.white)
        ref = [ob.lab(ob.xyz(a)) for a in meas]
        e1 = [c.de2000(r, ob.lab(ob.xyz(s))) for r, s in zip(ref, spec)]
        e2 = [c.de2000(r, ob.lab(ob.xyz(s))) for r, s in zip(ref, up)]
        e4 = [c.de2000(r, ob.lab(ob.xyz(s))) for r, s in zip(ref, hyb)]
        e3 = [c.de2000(r, ob.lab(np.linalg.solve(M, x * wr))) for r, x in zip(ref, srgb)]
        f = lambda e: f"{np.mean(e):.2f} / {np.percentile(e, 90):.2f} / {np.max(e):.2f}"
        out.append(f"| {L} | {f(e1)} | {f(e4)} | {f(e2)} | {f(e3)} |")
    md_ = q[:, 0] * q[:, 1]; mf_ = fitp[:, 0] * fitp[:, 1]   # melanin x thickness: only the product is identifiable
    cm = np.corrcoef(md_, mf_)[0, 1]; cb = np.corrcoef(q[:, 2], fitp[:, 2])[0, 1]
    out.append(f"\nRecovered against full-spectrum fits: melanin x epidermis thickness r = {cm:.2f} (median {np.median(md_):.3g} vs {np.median(mf_):.3g} um), "
               f"blood r = {cb:.2f} (median {np.median(q[:, 2]):.4f} vs {np.median(fitp[:, 2]):.4f}).\n")
(si.HERE / "reports" / "validate_rgb.md").write_text("\n".join(out) + "\n"); print("\n".join(out))
