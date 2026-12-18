#!/usr/bin/env python3
"""Calibrate the optics knobs (kb, ad; with --vd <um> blood packaged in vessels of that diameter) on a training half of the NIST subjects, then test on the other half.
Per subject the four skin parameters (melanin, epidermis thickness, blood, oxygenation) are fitted; the
knobs are global. Needs data/nist/skinrefl_v3.csv (fetch_nist.sh) and model/skin_coeffs.json (v form).
Writes model/skin_calibration.json and reports/calibrate_nist.md."""
import csv, json, pathlib, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_model as m, skin_optics as o

rows = list(csv.reader(open(o.HERE / "data" / "nist" / "skinrefl_v3.csv", encoding="latin-1")))
h = next(i for i, r in enumerate(rows) if r and r[0] == "Wavelength (nm)")
body = np.array([[float(c) for c in r[:401]] for r in rows[h + 1:] if r and r[0].replace(".", "").isdigit()])
nm = np.arange(380.0, 781.0, 5.0)
M = np.stack([np.interp(nm, body[:, 0], body[:, 4 + 4 * k]) for k in range(100)])
SEED = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 0
perm = np.random.default_rng(SEED).permutation(100); TR, TE = np.sort(perm[:50]), np.sort(perm[50:])
x = np.array(json.loads((o.HERE / "model" / "skin_coeffs.json").read_text())["values"])
dc = np.load(o.HERE / "data" / "mc_calib.npz"); ok = dc["Rl"] > 0.03
C = float(np.median(dc["Rn"][ok] / dc["Rl"][ok])); F0 = ((1.4 - 1) / 2.4) ** 2
LO = np.array([0.002, 10.0, 0.002, 0.5]); HI = np.array([0.40, 150.0, 0.08, 1.0]); EU = 0.9

VD = 0.0
def model(q, kb, ad, w=nm): return F0 + C * m.rho(x, w, q[0], EU, q[1] * 1e-4, q[2], q[3], kb, ad, VD)
def fit(y, kb, ad, mask=slice(None)):
    best = None
    for st in ([0.02, 50, 0.01, 0.8], [0.15, 90, 0.02, 0.7], [0.005, 30, 0.04, 0.95]):
        r = least_squares(lambda q: model(q, kb, ad, nm[mask]) - y[mask], st, bounds=(LO, HI), x_scale=[0.05, 40, 0.02, 0.2])
        if best is None or r.cost < best.cost: best = r
    return best.x, np.sqrt(2 * best.cost / len(nm[mask]))
def loss(kb, ad, ids): return float(np.mean([fit(M[k], kb, ad)[1] ** 2 for k in ids]))

ADMAX = float(sys.argv[sys.argv.index("--ad-max") + 1]) if "--ad-max" in sys.argv else 100.0
def calibrate():
    grid = [(kb, ad) for kb in np.linspace(0.15, 1.2, 6) for ad in np.linspace(30, ADMAX, 6)]
    L = [loss(kb, ad, TR[::2]) for kb, ad in grid]; kb, ad = grid[int(np.argmin(L))]
    for step in ((0.1, 7.0), (0.04, 3.0)):
        g2 = [(min(1.2, max(0.15, kb + i * step[0])), min(ADMAX, max(30, ad + j * step[1]))) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        L2 = [loss(a, b, TR) for a, b in g2]; kb, ad = g2[int(np.argmin(L2))]
    return kb, ad, loss(kb, ad, TR)
if "--vd" in sys.argv:   # blood packaging with a fixed vessel diameter [um]; (kb, ad) recalibrated for it
    VD = float(sys.argv[sys.argv.index("--vd") + 1]) * 1e-4
kb, ad, train_loss = calibrate()
print(f"vd {VD * 1e4:g} um: kb {kb:.3f} ad {ad:.1f} train loss {train_loss:.4e}", flush=True)
def evaluate(ids, kb, ad):
    P, rms, ext = [], [], []
    for k in ids:
        q, r = fit(M[k], kb, ad); P.append(q); rms.append(r)
        qe, _ = fit(M[k], kb, ad, (nm >= 400) & (nm <= 650)); e = model(qe, kb, ad) - M[k]; ext.append(e[nm > 650])
    P = np.array(P); ext = np.array(ext)
    atb = int((np.isclose(P, LO, rtol=1e-3) | np.isclose(P, HI, rtol=1e-3)).any(1).sum())
    return P, np.array(rms), ext, atb
if SEED != 0 or "--no-write" in sys.argv:   # cross-validation or search run: knobs and test score only
    P, rms, ext, atb = evaluate(TE, kb, ad)
    print(json.dumps({"seed": SEED, "kb": float(kb), "ad": float(ad), "vd": VD, "test_median_rms": float(np.median(rms)),
                      "test_max_rms": float(rms.max()), "test_red_median": float(np.median(np.sqrt((ext ** 2).mean(1))))}))
    sys.exit(0)
res = {"train": evaluate(TR, kb, ad), "test": evaluate(TE, kb, ad)}
cal = {"kb": float(kb), "ad": float(ad), "vd": VD, "eumelanin_share": EU, "F0": F0, "C": C, "train": TR.tolist(), "test": TE.tolist()}
(o.HERE / "model" / "skin_calibration.json").write_text(json.dumps(cal, indent=1) + "\n")
out = ["# Calibration of the skin optics on NIST skin reflectance\n",
       "Data: Barnes, Allen, Tsai, J. Res. NIST 122, 26 (2017), doi:10.6028/jres.122.026 (NIST; see README). 100 subjects, "
       "split at random (seed 0) into 50 training and 50 test subjects. Global knobs fitted on the training half only: "
       f"**kb = {kb:.3f}** (scale of the dermal bloodless absorption), **ad = {ad:.1f} cm^-1** (dermal reduced scattering at 500 nm)"
       + (f", **vessel diameter {VD * 1e4:g} um** (blood packaging; chosen by training loss, see the design doc). " if VD > 0 else ", homogeneous blood. ")
       + 
       f"Per subject: melanin, epidermis thickness, blood, oxygenation (eumelanin share {EU}). Model compared as F0 + c rho, F0 {F0:.4f}, c {C:.3f}.\n",
       "| set | RMS per subject: median / p90 / max | mean abs | subjects at a parameter bound | 655-780 nm predicted from 400-650 nm: median RMS / mean signed |",
       "|---|---|---|---|---|"]
for n, (P, rms, ext, atb) in res.items():
    er = np.sqrt((ext ** 2).mean(1))
    out.append(f"| {n} | {np.median(rms):.4f} / {np.percentile(rms, 90):.4f} / {rms.max():.4f} | {rms.mean():.4f} | {atb} of {len(rms)} | {np.median(er):.4f} / {ext.mean():+.4f} |")
P = res["test"][0]
out.append("\nRecovered parameters on the test half, percentiles 5 / 50 / 95:\n")
for n, k in (("melanin fraction", 0), ("epidermis um", 1), ("blood fraction", 2), ("oxygenation", 3)):
    out.append(f"- {n}: " + " / ".join(f"{v:.3g}" for v in np.percentile(P[:, k], [5, 50, 95])))
E = np.array([model(q, kb, ad) - M[k] for q, k in zip(P, TE)])
out.append("\nMean signed error on the test half by wavelength (nm: error): " +
           ", ".join(f"{int(w)}: {e:+.3f}" for w, e in zip(nm[::8], E.mean(0)[::8])))
np.savez(o.HERE / "data" / "nist" / "calib_fit.npz", test_params=P, test_ids=TE)
(o.HERE / "reports" / "calibrate_nist.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
