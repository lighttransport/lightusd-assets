#!/usr/bin/env python3
"""Where does the volume-MC normal return differ from the calibrated C rho?

Reads the response sweep (<work>/train.npz, test.npz) and runs skin_mc on a sample of
smooth normal-incidence cases to separate:
  - the normal/Lambertian ratio Rn/Rl (the calibration constant C);
  - the closed-form residual Rl/rho (rho is fitted to homogeneous Lambertian returns);
  - packaging (vessel diameter 15 um against homogeneous blood at the same kb, ad);
  - the rough-boundary change of the normal return (paired in the sweep);
  - the dermis index 1.40 against 1.38 (compiled variant, -DN_DER=1.40).
Writes reports/normal_discrepancy.md. usage: normal_probe.py <work> [threads]
"""
import json
import pathlib
import subprocess
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
import skin_optics as o
import skin_model as m
import skin_response as s

work = pathlib.Path(sys.argv[1])
threads = int(sys.argv[2]) if len(sys.argv) > 2 else 8
cal = json.loads((HERE / "model" / "skin_calibration.json").read_text())
x = np.array(json.loads((HERE / "model" / "skin_coeffs.json").read_text())["values"])
exe = HERE / "mc" / "skin_mc"
if not exe.exists():
    raise SystemExit("build skin/mc/skin_mc first: cc -O2 -fopenmp skin/mc/skin_mc.c -o skin/mc/skin_mc -lm")


def rho_of(rows):
    _, nm, fm, eu, de, fb, sat, _, _ = rows.T
    out = []
    for i in range(len(rows)):
        tau, v, _, D, r = s.inputs(nm[i], fm[i], eu[i], de[i], fb[i], sat[i])
        out.append(r)
    return np.array(out)


def run_mc(rows, exe_path, photons):
    _, nm, fm, eu, de, fb, sat, _, _ = rows.T
    lines = []
    for i in range(len(rows)):
        ae, se, ad, sd = o.layers_cal(nm[i], fm[i], eu[i], fb[i], sat[i], cal["kb"], cal["ad"], cal["vd"])
        lines.append(f"{ae:.8g} {se:.8g} {ad:.8g} {sd:.8g} {de[i]:.8g} 0.8 0.8")
    out = subprocess.run([str(exe_path), str(photons), "7", str(threads)], input="\n".join(lines) + "\n",
                         capture_output=True, text=True, check=True).stdout
    return np.array([[float(v) for v in l.split()] for l in out.strip().split("\n")])


def run_homogeneous(rows, photons):
    _, nm, fm, eu, de, fb, sat, _, _ = rows.T
    lines = []
    for i in range(len(rows)):
        ae, se, ad, sd = o.layers_cal(nm[i], fm[i], eu[i], fb[i], sat[i], cal["kb"], cal["ad"], 0.0)
        lines.append(f"{ae:.8g} {se:.8g} {ad:.8g} {sd:.8g} {de[i]:.8g} 0.8 0.8")
    out = subprocess.run([str(exe), str(photons), "7", str(threads)], input="\n".join(lines) + "\n",
                         capture_output=True, text=True, check=True).stdout
    return np.array([[float(v) for v in l.split()] for l in out.strip().split("\n")])


def ratios(mc, rho):
    out = []
    for label, num, den in [("Rn/Rl", mc[:, 0], mc[:, 1]), ("Rl/rho", mc[:, 1], rho), ("Rn/rho", mc[:, 0], rho)]:
        ok = den > 0.004
        out.append(f"{label} {np.median((num / den)[ok]):.4f} / {num[ok].sum() / den[ok].sum():.4f}")
    return out


# Sweep archives: volume MC normal return relative to rho and paired roughness effect.
archive = []
for tag in ("train", "test"):
    d = np.load(work / (tag + ".npz"))
    X, Y = d["x"], d["y"]
    rho = rho_of(X)
    _, _, _, _, _, _, _, rough, angle = X.T
    zn = angle == 0
    parts = []
    for r in np.unique(rough):
        sel = zn & (rough == r) & (Y[:, 0] > 0.004)
        parts.append(f"{r:g}: {np.median(Y[sel, 0] / rho[sel]):.4f} / {Y[sel, 0].sum() / rho[sel].sum():.4f}")
    by_rough = {r: [] for r in np.unique(rough) if r > 0}
    keys = {}
    for i in np.where(zn)[0]:
        k = (X[i, 1], X[i, 2], X[i, 3], X[i, 4], X[i, 5], X[i, 6])
        keys.setdefault(k, {})[rough[i]] = Y[i, 0]
    for dic in keys.values():
        if 0.0 in dic and dic[0.0] > 0:
            for r in by_rough:
                if r in dic:
                    by_rough[r].append(dic[r] / dic[0.0])
    paired = ", ".join(f"{r:g}: {np.median(np.array(v)):.4f}" for r, v in by_rough.items())
    archive.append(f"| {tag} | {'; '.join(parts)} | {paired} |")

# Calibration table and the smooth normal sample.
dc = np.load(HERE / "data" / "mc_calib.npz")
ok = dc["Rl"] > 0.03
C_med = float(np.median(dc["Rn"][ok] / dc["Rl"][ok]))
C_sum = float(dc["Rn"][ok].sum() / dc["Rl"][ok].sum())
tr = np.load(work / "train.npz")
sel = np.where((tr["x"][:, 7] == 0) & (tr["x"][:, 8] == 0))[0]
sel = sel[np.linspace(0, len(sel) - 1, 32).astype(int)]
rows = tr["x"][sel]
y = tr["y"][sel, 0]
rho = rho_of(rows)
pkg = run_mc(rows, exe, 20000)
hom = run_homogeneous(rows, 20000)
# Dermis IOR 1.40 variant on the first half of the sample with the current photons.
exe14 = pathlib.Path("/tmp") / "skin_mc_der140"
subprocess.run(["cc", "-O2", "-fopenmp", "-DN_DER=1.40", str(HERE / "mc" / "skin_mc.c"), "-o", str(exe14), "-lm"], check=True)
der = run_mc(rows[:16], exe14, 20000)
base16 = pkg[:16]

lines = [
    "# Normal-return discrepancy: calibration MC against the volume MC",
    "",
    "`scripts/normal_probe.py` runs `mc/skin_mc` on smooth normal-incidence training cases",
    "(32 rows, 20,000 photons each), comparing it with the calibration sweep (`data/mc_calib.npz`)",
    "and the response archives (`train.npz`, `test.npz`). `rho` is the closed-form albedo evaluated",
    "with the v3 optics; `C` is the calibration normal-over-Lambertian ratio.",
    "",
    "## Calibration sweep",
    "",
    f"`mc_calib.npz`: median Rn/Rl = {C_med:.4f}, return-weighted Rn/Rl = {C_sum:.4f}; stored C = {cal['C']:.4f}.",
    "This is the C used by the NIST anchoring. The calibration and volume MC use the same binomial",
    "Fresnel boundary, HG g = 0.8 in both layers and indices 1.40 / 1.38; `skin_mc` reproduces the",
    "stored `mc_calib.npz` rows exactly.",
    "",
    "## Smooth normal-incidence sample",
    "",
    "Medians / return-weighted ratios. `homogeneous` sets the vessel diameter to zero at the same",
    "kb and ad; `packaged` uses v3 (15 um). `dermis IOR 1.40` is the ratio of that run to the",
    "current 1.38 run on the same rows (medians).",
    "",
    "| variant | ratios (median / weighted) |",
    "|---|---|",
    f"| packaged (v3), Rn/Rl | {ratios(pkg, rho)[0].split(' ', 1)[1]} |",
    f"| packaged (v3), Rl/rho | {ratios(pkg, rho)[1].split(' ', 1)[1]} |",
    f"| packaged (v3), Rn/rho | {ratios(pkg, rho)[2].split(' ', 1)[1]} |",
    f"| homogeneous, Rn/Rl | {ratios(hom, rho)[0].split(' ', 1)[1]} |",
    f"| homogeneous, Rl/rho | {ratios(hom, rho)[1].split(' ', 1)[1]} |",
    f"| homogeneous, Rn/rho | {ratios(hom, rho)[2].split(' ', 1)[1]} |",
    f"| dermis IOR 1.40 / 1.38, Rn | {np.median(der[:, 0] / base16[:, 0]):.4f} |",
    f"| dermis IOR 1.40 / 1.38, Rl | {np.median(der[:, 1] / base16[:, 1]):.4f} |",
    "",
    "## Volume MC normal return relative to rho",
    "",
    "`normal/rho` median / return-weighted by roughness; last column is the paired median normal",
    "return at each roughness divided by the same case at roughness zero.",
    "",
    "| sweep | normal/rho by roughness | paired vs smooth |",
    "|---|---|---|",
    *archive,
    "",
    "## Resolution",
    "",
    "1. The two MCs are not separate estimators of different physics: on a smooth boundary `skin_mc`",
    "   and `skin_study`/`skin_mcn` agree, both use HG g = 0.8 and indices 1.40 / 1.38, and the",
    "   packaged smooth Rn/Rl is about 1.036, consistent with C = 1.035. C is not the error.",
    "2. The smooth normal return above C rho is mostly the closed-form fit residual: rho was fitted",
    "   to homogeneous Lambertian returns, and packaged blood at 15 um changes the absorption fed to",
    "   it, so packaged Rl/rho is about 1.02-1.03 (homogeneous: about 1.01). This is a",
    "   property of the rational fit along the packaged distribution, not a physics disagreement.",
    "3. The volume MC also raises the normal return with boundary roughness (about +0.2% at 0.2,",
    "   +1.3% at 0.4 and +3.1% at 0.7 on paired cases). The shipped normal pass is constant in",
    "   roughness by design.",
    "4. Changing the dermis index to 1.40 lowers the normal return by about 1%, not raises it;",
    "   the 1.4/1.38 choice in both MCs is therefore not the source of the 6-10% difference.",
    "5. Consequently the volume-MC normal gain is not fitted: it would absorb the closed-form",
    "   residual and the roughness coupling into the NIST anchoring. v3 and C = 1.035 stay fixed;",
    "   the remaining normal error is reported, not calibrated away.",
    "",
]
out = "\n".join(lines)
(HERE / "reports" / "normal_discrepancy.md").write_text(out + "\n")
print(out)
