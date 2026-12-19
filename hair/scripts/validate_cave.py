#!/usr/bin/env python3
"""LightHairBSDF pigments against measured hair: the CAVE multispectral hair image (scripts/fetch_cave.sh).

Calibration: per band an affine map from camera value to reflectance through the six ColorChecker neutral
patches N8 to black (0.591, 0.362, 0.198, 0.090, 0.031); the white patch is clipped in the image (it reads
the same value at 450-700 nm) and is not used. Bands below 420 nm are dropped (the patches do not fall on
a line there).

Swatch model: a dense swatch of fibers is a semi-infinite scattering medium whose scatterers are fibers of
albedo a(nm) = the fiber's h-averaged total lobe energy at normal incidence (LightHairBSDF, no medulla).
Its reflectance is Kubelka-Munk's R = s (1 + q - sqrt(q^2 + 2 q)) with q = K/S = c (1 - a) / a. The fiber's
surface reflection (R lobe) is mirror-like and mostly misses an off-specular camera, so it enters a with a
weight kappa. s in (0, 1) (coverage), c (absorption-to-backscatter ratio) and kappa in (0, 1) are global; each swatch has its own
eumelanin and pheomelanin. With six swatches, the global pair is also checked leave-one-out.

Colour: CIEDE2000 of model against measurement under D65, A and F11 (spectra held flat outside 420-700),
next to an RGB pipeline that keeps the D65 sRGB colour and multiplies it by the illuminant's sRGB white."""
import json, pathlib, sys
import numpy as np
from PIL import Image
from scipy.optimize import least_squares
HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts")); sys.path.insert(0, str(HERE.parent / "skin" / "scripts"))
import hair_optics as ho, skin_colour as sc

D = HERE / "data" / "cave" / "hairs_ms"
cube = np.stack([np.asarray(Image.open(D / f"hairs_ms_{i:02d}.png")).astype(float) for i in range(1, 32)], -1)
WL = np.arange(400.0, 701.0, 10.0)
REF = np.array([0.591, 0.362, 0.198, 0.090, 0.031])
PATCH = [(170, 215), (245, 290), (320, 370), (392, 440), (462, 505)]
grey = np.array([cube[20:60, a:b].mean((0, 1)) for a, b in PATCH])
SW = {"black": (20, 100), "dark brown": (135, 205), "blond": (235, 290), "auburn": (310, 345),
      "red-brown": (365, 420), "dark": (450, 500)}
raw = {k: cube[150:450, a:b].mean((0, 1)) for k, (a, b) in SW.items()}
gain = np.zeros(31); off = np.zeros(31); calres = []
for j in range(31):
    A = np.stack([grey[:, j], np.ones(5)], 1); (gain[j], off[j]), *_ = np.linalg.lstsq(A, REF, rcond=None)
    calres.append(np.abs(A @ [gain[j], off[j]] - REF).max())
meas = {k: np.clip(v * gain + off, 1e-4, None)[2:] for k, v in raw.items()}
WLm = WL[2:]
calres = calres[2:]

# fiber albedo a(sigma_a), tabulated in log sigma_a
SG = np.concatenate([[0.0], np.geomspace(1e-3, 60.0, 160)])
AT = np.array([ho.h_average(0.0, s)[0] for s in SG])   # R, TT, TRT, TRRT+
NG = 3                                                  # global parameters: s, c, kappa
def albedo(sa, kap):
    l = np.log(sa + 1e-3); x = np.log(SG + 1e-3)
    return kap * np.interp(l, x, AT[:, 0]) + sum(np.interp(l, x, AT[:, k]) for k in (1, 2, 3))
def swatch(sa, s, c, kap):
    a = np.clip(albedo(sa, kap), 1e-6, 1); q = c * (1 - a) / a
    return s * (1 + q - np.sqrt(q * q + 2 * q))
def model(p, names, nm):
    s, c, kap = 1 / (1 + np.exp(-p[0])), np.exp(p[1]), 1 / (1 + np.exp(-p[2])); out = {}
    for i, n in enumerate(names):
        eu, ph = np.exp(p[NG + 2 * i]), np.exp(p[NG + 1 + 2 * i])
        out[n] = swatch(ho.sigma_a(nm, eu, ph), s, c, kap)
    return out
def fit(names, fix=None):
    def res(p):
        if fix is not None: p = np.concatenate([fix, p])
        m = model(p, names, WLm); return np.concatenate([m[n] - meas[n] for n in names])
    x0 = np.concatenate([[1.0, np.log(0.2), 0.0] if fix is None else [], np.tile([0.0, -1.0], len(names))])
    r = least_squares(res, x0, bounds=(-12, 6) if fix is None else (-12, 4))
    return (r.x if fix is None else np.concatenate([fix, r.x]))

names = list(SW)
p = fit(names)
mod = model(p, names, WLm)

cmf, ill = sc.load(HERE.parent.parent / "lightrt" / "examples" / "mtlxrender")
def full(spec_nm, spec):  # hold ends outside 420-700
    return np.interp(sc.NM, spec_nm, spec)
obs = {k: sc.Obs(cmf, ill[k]) for k in ("D65", "A", "F11") if k in ill}
d65 = obs["D65"]; M = sc.M_XYZ_TO_RGB
def srgb_white(o): return M @ (o.xyz(np.ones(len(sc.NM))) / o.white[1]) / (M @ (d65.white / d65.white[1]))

out = ["# LightHairBSDF pigments against the CAVE multispectral hair image\n",
       "Data: CAVE multispectral database, skin and hair, `hairs_ms` (Yasuma et al., IEEE TIP 2010), fetched by "
       "`scripts/fetch_cave.sh` and not committed. Calibrated per band through the ColorChecker neutral row "
       f"(largest calibration residual {max(calres):.4f}); 420-700 nm.\n",
       f"Swatch model (see script): global s = {1 / (1 + np.exp(-p[0])):.3f}, c = {np.exp(p[1]):.3f}, "
       f"surface-reflection weight kappa = {1 / (1 + np.exp(-p[2])):.3f}.\n",
       "| swatch | eumelanin | pheomelanin | RMS | max abs | dE00 D65 | dE00 A | dE00 F11 | RGB pipeline dE00 A | RGB pipeline dE00 F11 |",
       "|---|---|---|---|---|---|---|---|---|---|"]
summ = {}
for i, n in enumerate(names):
    e = mod[n] - meas[n]; mf, ff = full(WLm, meas[n]), full(WLm, mod[n])
    de = {k: sc.de2000(o.lab(o.xyz(mf)), o.lab(o.xyz(ff))) for k, o in obs.items()}
    rgb65 = M @ (d65.xyz(ff) / d65.white[1]) / (M @ (d65.white / d65.white[1]))  # white-balanced D65 sRGB
    rp = {}
    for k in ("A", "F11"):
        o = obs[k]; rgbk = rgb65 * srgb_white(o)
        xyz = np.linalg.solve(M, rgbk * (M @ (d65.white / d65.white[1]))) * o.white[1]
        rp[k] = sc.de2000(o.lab(o.xyz(mf)), o.lab(xyz))
    summ[n] = dict(eu=float(np.exp(p[NG + 2 * i])), ph=float(np.exp(p[NG + 1 + 2 * i])),
                   rms=float(np.sqrt((e ** 2).mean())), de=de, rgb=rp)
    out.append(f"| {n} | {summ[n]['eu']:.2f} | {summ[n]['ph']:.2f} | {summ[n]['rms']:.4f} | {np.abs(e).max():.4f} | "
               f"{de['D65']:.2f} | {de['A']:.2f} | {de['F11']:.2f} | {rp['A']:.2f} | {rp['F11']:.2f} |")
# leave-one-out on the global pair
loo = []
for n in names:
    q = fit([m for m in names if m != n]); g = q[:NG]
    q1 = fit([n], fix=g); e = model(q1, [n], WLm)[n] - meas[n]; loo.append(float(np.sqrt((e ** 2).mean())))
out += ["", "Leave-one-out (global s, c fitted without the swatch, then its pigments alone): RMS " +
        ", ".join(f"{n} {v:.4f}" for n, v in zip(names, loo)) + ".", "",
        "Measured and fitted reflectance at 450 / 550 / 650 nm:", "",
        "| swatch | measured | fitted |", "|---|---|---|"]
for n in names:
    k = [np.argmin(np.abs(WLm - w)) for w in (450, 550, 650)]
    out.append(f"| {n} | {' / '.join(f'{meas[n][j]:.3f}' for j in k)} | {' / '.join(f'{mod[n][j]:.3f}' for j in k)} |")
out += ["", "Findings:", "",
 "- The pigments reproduce the measured shapes of the light swatches (blond, auburn, red-brown: "
 "CIEDE2000 1.3-3.5 under D65, A and F11). The dark swatches are limited by the swatch model's floor: "
 "about 0.033 where black hair measures 0.018 at 450 nm. The floor is the fiber's surface reflection "
 "seen through the Kubelka-Munk mapping; it is a limit of this swatch model, not a measured property of "
 "the fibers.",
 "- Eumelanin and pheomelanin are not separately identifiable from 420-700 nm reflectance: their spectra "
 "(exponents -3.33 and -4.70) are nearly proportional there. The split moves between swatches (black "
 "fits with pheomelanin 13), while the total absorption is stable. As with skin thickness and melanin, only "
 "the combination is measured.",
 "- Under A and F11 the spectral model is closer to the measurement than an RGB pipeline that keeps the "
 "D65 colour, for 5 of 6 swatches (equal for black): the per-wavelength absorption carries the "
 "metamerism that an RGB albedo cannot.",
 "- The image is lit non-uniformly: the white patch varies by about 25% top to bottom and is clipped. The "
 "swatches are calibrated through the patch row above them, so absolute levels are uncertain by about that "
 "much; the global scale s absorbs part of it."]
# second swatch model: the path-traced tress (render_curve.py), one global scale
tc = HERE / "model" / "tress_curve.json"
if tc.exists():
    cur = json.loads(tc.read_text()); cs, cr = np.array(cur["sigma"]), np.array(cur["R"])
    def rtress(sa): return np.interp(np.log(sa + 0.01), np.log(cs + 0.01), np.log(cr)).__array__()
    def fit2():
        def res(q):
            s = np.exp(q[0]); out_ = []
            for i, n in enumerate(names):
                sa = ho.sigma_a(WLm, np.exp(q[1 + 2 * i]), np.exp(q[2 + 2 * i]))
                out_.append(s * np.exp(rtress(sa)) - meas[n])
            return np.concatenate(out_)
        r = least_squares(res, np.concatenate([[0.0], np.tile([-2.0, -3.0], len(names))]), bounds=(-14, 4))
        return r.x
    q = fit2(); s2 = np.exp(q[0])
    out += ["", "## Swatch model 2: the path-traced tress", "",
            "R(nm) = s R_tress(sigma_a(nm)), with R_tress from `render_curve.py` (mtlxrender --spectral, tubes, 256 bounces, "
            f"uniform dome) and one global scale s = {s2:.3f}. This is the renderer's own multiple scattering, so these "
            "pigments are the ones that reproduce the swatches in a LightRT render of that tress.", "",
            "| swatch | eumelanin | pheomelanin | sigma_a at 650 nm | RMS | dE00 D65 | dE00 A | dE00 F11 |", "|---|---|---|---|---|---|---|---|"]
    tot = []
    for i, n in enumerate(names):
        eu, ph = np.exp(q[1 + 2 * i]), np.exp(q[2 + 2 * i])
        mm = s2 * np.exp(rtress(ho.sigma_a(WLm, eu, ph))); e = mm - meas[n]; tot.append(np.sqrt((e ** 2).mean()))
        mf, ff = full(WLm, meas[n]), full(WLm, mm)
        de = {k: sc.de2000(o.lab(o.xyz(mf)), o.lab(o.xyz(ff))) for k, o in obs.items()}
        out.append(f"| {n} | {eu:.3f} | {ph:.3f} | {float(ho.sigma_a(650.0, eu, ph)):.3f} | {tot[-1]:.4f} | "
                   f"{de['D65']:.2f} | {de['A']:.2f} | {de['F11']:.2f} |")
    out += ["", f"Median RMS {np.median(tot):.4f} (Kubelka-Munk model: {np.median([summ[n]['rms'] for n in names]):.4f}). "
            "The rendered tress is deep (about 50 fiber diameters) and traps light, so it needs far less absorption than "
            "the Kubelka-Munk fit for the same reflectance: the pigment concentrations a swatch implies depend on the "
            "swatch's structure, which the image does not record. Swatch model 2 is the one consistent with the "
            "renderer; with it, rendered and measured swatches agree by construction of the fit, not by "
            "prediction. The scale s exceeds 1: the curve is for a uniform dome, while the image is lit by a "
            "directional lamp and calibrated through the patch row above the swatches, so s absorbs that "
            "difference in lighting and is not a coverage.",
            "",
            "This also explains the earlier render check (render_tress.md): rendered pigmented tresses looked dark "
            "next to the Kubelka-Munk prediction because that model's free constants, not the renderer, set the "
            "relation between absorption and swatch reflectance."]
(HERE / "reports" / "validate_cave.md").write_text("\n".join(out) + "\n")
(HERE / "model" / "cave_fit.json").write_text(json.dumps(dict(s=float(1 / (1 + np.exp(-p[0]))), c=float(np.exp(p[1])), kappa=float(1 / (1 + np.exp(-p[2]))),
                                                            swatches=summ, loo_rms=dict(zip(names, loo))), indent=1))
print("\n".join(out))
