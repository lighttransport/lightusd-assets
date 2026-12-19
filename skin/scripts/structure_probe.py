#!/usr/bin/env python3
"""Does a richer skin structure fit measured skin better? Fits NIST training subjects directly with the MC
(skin_mcn, common random numbers), at the calibrated optics (kb, ad), for:
  2L  epidermis / dermis                         (fm, de, fb, S)                      -- the shipped structure
  3L  epidermis / upper dermis 150 um / dermis   (fm, de, fb_upper, fb_deep, S)
  4L  3L with subcutaneous fat below 1.5 mm      (same parameters; fat: base absorption, mu_s'(500) 12 cm^-1, b 0.7)
  2P  2L with blood in vessels of diameter D      (fm, de, fb, D, S): blood absorption times the packaging factor
      (1 - exp(-mu_bl D)) / (mu_bl D) (Verkruysse et al. 1997, cylinders approximated as slabs)
  2V, 3V, 4V  2L, 3L, 4L with the shipped packaging (vessel diameter vd of model/skin_calibration.json):
      does a finer structure still help once blood is packaged?
usage: structure_probe.py [subjects] [photons] [kinds, comma separated, default 2L,3L,4L] [report name]."""
import csv, json, pathlib, subprocess, sys, time
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_optics as o
NS = int(sys.argv[1]) if len(sys.argv) > 1 else 10; PH = int(sys.argv[2]) if len(sys.argv) > 2 else 4000
KINDS = sys.argv[3].split(",") if len(sys.argv) > 3 else ["2L", "3L", "4L"]
REPORT = sys.argv[4] if len(sys.argv) > 4 else "structure_probe.md"
cal = json.loads((o.HERE / "model" / "skin_calibration.json").read_text()); kb, ad = cal["kb"], cal["ad"]
rows = list(csv.reader(open(o.HERE / "data" / "nist" / "skinrefl_v3.csv", encoding="latin-1")))
h = next(i for i, r in enumerate(rows) if r and r[0] == "Wavelength (nm)")
body = np.array([[float(v) for v in r[:401]] for r in rows[h + 1:] if r and r[0].replace(".", "").isdigit()])
WL = o.WL; DU, DD = 150e-4, 0.15

def stack(kind, q):
    fm, de, fbu, fbd, s = q
    me = fm * o.melanin_mua(WL, 0.9) + (1 - fm) * o.base_mua(WL); se = o.epi_musp(WL)
    sd = ad * np.power(WL / 500.0, -o.DER_B); mb = kb * o.base_mua(WL)
    bl = o.blood_mua(WL, s)
    if kind == "2P":   # fbd holds the vessel diameter [cm]
        x = bl * fbd; bl = bl * (1 - np.exp(-x)) / x
    if kind.endswith("V"):   # shipped packaging
        x = bl * cal["vd"]; bl = bl * (1 - np.exp(-x)) / x
    mu = fbu * bl + (1 - fbu) * mb; md = fbd * bl + (1 - fbd) * mb
    out = []
    for i in range(len(WL)):
        L = [(me[i], se[i], 0.8, 1.40, de)]
        if kind in ("2L", "2P", "2V"): L.append((mu[i], sd[i], 0.8, 1.38, 0))
        else:
            L += [(mu[i], sd[i], 0.8, 1.38, DU), (md[i], sd[i], 0.8, 1.38, DD - DU)]
            if kind in ("4L", "4V"): L.append((0.3 * o.base_mua(WL)[i], 12.0 * (WL[i] / 500.0) ** -0.7, 0.8, 1.44, 0))
        out.append(f"{len(L)} " + " ".join(f"{a:.6g} {b:.6g} {g} {n} {d:.6g}" for a, b, g, n, d in L))
    return out

def mc(lines):
    r = subprocess.run([str(o.HERE / "mc" / "skin_mcn"), str(PH), "11", "16"], input="\n".join(lines) + "\n",
                       capture_output=True, text=True, check=True)
    return np.array([float(l.split()[0]) for l in r.stdout.split("\n") if l])

LO = np.array([0.002, 10e-4, 0.0005, 0.0005, 0.5]); HI = np.array([0.40, 150e-4, 0.15, 0.15, 1.0])
LOP = np.array([0.002, 10e-4, 0.0005, 2e-4, 0.5]); HIP = np.array([0.40, 150e-4, 0.15, 60e-4, 1.0])   # 2P: D 2-60 um
def fit(kind, y):
    LO_, HI_ = (LOP, HIP) if kind == "2P" else (LO, HI)
    def res(z):
        q = LO_ + (HI_ - LO_) / (1 + np.exp(-z)); q = q.copy()
        if kind in ("2L", "2V"): q[3] = q[2]
        return cal["F0"] + cal["C"] * mc(stack(kind, q)) - y
    best = None
    for z0 in ([-3, 0, -2, -2, 0],):
        r = least_squares(res, np.array(z0, float), diff_step=0.05, max_nfev=25)
        if best is None or r.cost < best.cost: best = r
    q = LO_ + (HI_ - LO_) / (1 + np.exp(-best.x)); return q, best.fun

ids = cal["train"][:NS]
out = [f"# Skin structure probe: direct MC fits to {NS} NIST training subjects ({PH} photons per wavelength)\n",
       "Spectral RMS of the best fit (F0 + c R, calibrated kb and ad, 21 wavelengths 380-780 nm) and the signed error at 420 nm.\n",
       "| subject | " + " | ".join(f"{k} RMS" for k in KINDS) + " | " + " | ".join(f"{k} err 420" for k in KINDS) + " | fitted 4th parameter |",
       "|---|" + "---|" * (2 * len(KINDS) + 1)]
t0 = time.time(); agg = {k: [] for k in KINDS}
for k in ids:
    y = np.interp(WL, body[:, 0], body[:, 4 + 4 * k]); row = [str(k)]; e420 = []; q4 = []
    for kind in KINDS:
        q, f = fit(kind, y); agg[kind].append(f); row.append(f"{np.sqrt((f ** 2).mean()):.4f}"); e420.append(f"{f[2]:+.3f}")
        q4.append(f"{kind} {q[3]:.4g}")
    out.append("| " + " | ".join(row + e420 + ["; ".join(q4)]) + " |"); print(out[-1], f"{time.time() - t0:.0f}s", flush=True)
for kind, F in agg.items():
    F = np.array(F); out.append(f"\n{kind}: median RMS {np.median(np.sqrt((F ** 2).mean(1))):.4f}; mean error per wavelength (nm: err) "
                                + ", ".join(f"{int(w)}: {e:+.3f}" for w, e in zip(WL, F.mean(0))))
(o.HERE / "reports" / REPORT).write_text("\n".join(out) + "\n"); print("\n".join(out[-len(KINDS):]))
