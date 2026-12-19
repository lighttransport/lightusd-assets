#!/usr/bin/env python3
"""Second skin validation: the calibrated model (v3: kb, ad, vessel diameter from NIST forearms) against the
International Skin Spectra Archive (scripts/fetch_issa.sh), which covers other body sites and ethnic groups.
Nothing is refitted globally: per record the four skin parameters are fitted as in calibrate_nist.py, on
the record's own wavelengths within 380-740 nm. Records are sampled: up to N per (body site, group).
usage: validate_issa.py [N per cell, default 12]"""
import collections, json, pathlib, sys
import numpy as np, openpyxl
from scipy.optimize import least_squares
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_model as m, skin_optics as o

NPC = int(sys.argv[1]) if len(sys.argv) > 1 else 12
cal = json.loads((o.HERE / "model" / "skin_calibration.json").read_text())
kb, ad, vd, EU, F0, C = cal["kb"], cal["ad"], cal["vd"], cal["eumelanin_share"], cal["F0"], cal["C"]
x = np.array(json.loads((o.HERE / "model" / "skin_coeffs.json").read_text())["values"])
LO = np.array([0.002, 10.0, 0.002, 0.5]); HI = np.array([0.40, 150.0, 0.08, 1.0])
def model(q, w): return F0 + C * m.rho(x, w, q[0], EU, q[1] * 1e-4, q[2], q[3], kb, ad, vd)
def fit(w, y):
    best = None
    for st in ([0.02, 50, 0.01, 0.8], [0.15, 90, 0.02, 0.7], [0.005, 30, 0.04, 0.95]):
        r = least_squares(lambda q: model(q, w) - y, st, bounds=(LO, HI), x_scale=[0.05, 40, 0.02, 0.2])
        if best is None or r.cost < best.cost: best = r
    return best.x, float(np.sqrt(2 * best.cost / len(w))), model(best.x, w) - y

wb = openpyxl.load_workbook(o.HERE / "data" / "issa" / "issa.xlsx", read_only=True)
codes = {"site": {}, "group": {}, "origin": {}}
for r in wb["Coding Scheme"].iter_rows(values_only=True):
    if r and len(r) > 16 and isinstance(r[15], int) and r[16]: codes["site"][r[15]] = r[16]
    if r and len(r) > 7 and isinstance(r[6], str) and r[7] and len(r[6]) == 2: codes["group"][r[6]] = r[7]
    if r and len(r) > 4 and isinstance(r[3], int) and r[4]: codes["origin"][r[3]] = r[4]
ws = wb["ISSA"]; rows = ws.iter_rows(values_only=True)
for _ in range(11): next(rows)
hdr = next(rows); WLS = [v for v in hdr[13:] if isinstance(v, (int, float))]; NW = len(WLS)
cells = collections.defaultdict(list)
for r in rows:
    if not r or not isinstance(r[0], (int, float)): continue
    site, grp = r[6], r[3]
    w0, w1 = r[9], r[10]
    vals = np.array([v if isinstance(v, (int, float)) else np.nan for v in r[13:13 + NW]], float)
    cells[(site, grp)].append((int(r[0]), int(r[2]), vals, w0, w1, r[8], r[1], r[7]))
rng = np.random.default_rng(0)
WL = np.array(WLS, float)
res = []
for key in sorted(cells, key=str):
    recs = cells[key]; pick = rng.choice(len(recs), min(NPC, len(recs)), replace=False)
    for i in pick:
        rec, subj, vals, w0, w1, spin, origin, instr = recs[i]
        mk = (WL >= max(380, w0 or 0)) & (WL <= min(740, w1 or 1e9)) & np.isfinite(vals)
        if mk.sum() < 20: continue
        y = vals[mk] / 100.0
        if not (0.01 < y.mean() < 0.9): continue
        q, rms, e = fit(WL[mk], y)
        res.append(dict(site=key[0], group=key[1], rec=rec, rms=rms, spin=spin, origin=origin, instr=instr, w1=w1,
                        bound=bool(np.any(np.isclose(q, LO, rtol=1e-3) | np.isclose(q, HI, rtol=1e-3))),
                        err=dict(zip(WL[mk].tolist(), e.tolist()))))
def summ(rs):
    v = np.array([r["rms"] for r in rs]); return len(v), np.median(v), np.percentile(v, 90), v.max()
out = ["# Skin model v3 against the International Skin Spectra Archive (ISSA)\n",
       "Data: Lu et al., Scientific Data 12, 487 (2025), doi:10.1038/s41597-025-04857-5; data "
       "doi:10.6084/m9.figshare.28228571 (fetched by `scripts/fetch_issa.sh`, not committed; no licence stated). "
       f"Calibration unchanged (kb {kb}, ad {ad}, vessel diameter {vd * 1e4:g} um, from NIST forearms). Per record "
       f"the four skin parameters are fitted on 380-740 nm (the record's range). Sample: up to {NPC} records per "
       "(body site, group), seed 0. For reference, NIST forearm test subjects: median RMS 0.0123, p90 0.0186.\n",
       f"All: {len(res)} records, RMS median {summ(res)[1]:.4f}, p90 {summ(res)[2]:.4f}, max {summ(res)[3]:.4f}; "
       f"{sum(r['bound'] for r in res)} at a parameter bound.\n",
       "| body site | records | RMS median | p90 | max |", "|---|---|---|---|---|"]
for s in sorted({r["site"] for r in res}, key=str):
    n, md, p9, mx = summ([r for r in res if r["site"] == s])
    out.append(f"| {codes['site'].get(s, s)} | {n} | {md:.4f} | {p9:.4f} | {mx:.4f} |")
out += ["", "| group | records | RMS median | p90 | max |", "|---|---|---|---|---|"]
for g in sorted({r["group"] for r in res}, key=str):
    n, md, p9, mx = summ([r for r in res if r["group"] == g])
    out.append(f"| {codes['group'].get(g, g)} | {n} | {md:.4f} | {p9:.4f} | {mx:.4f} |")
ws_ = sorted({w for r in res for w in r["err"]})
mean = {w: np.mean([r["err"][w] for r in res if w in r["err"]]) for w in ws_}
out += ["", "Mean signed error by wavelength (model - measured): " +
        ", ".join(f"{int(w)}: {mean[w]:+.3f}" for w in ws_ if int(w) % 40 == 20 or int(w) == 740) + "."]
out += ["", "Error at the long end by data origin (ISSA origin code; instrument; SCI/SCE; last wavelength):", "",
        "| origin | records | instrument | spin | end nm | RMS median | err 700 | err 720 | err 740 |", "|---|---|---|---|---|---|---|---|---|"]
for og in sorted({r["origin"] for r in res}, key=str):
    rs = [r for r in res if r["origin"] == og]
    def me(w):
        v = [r["err"][w] for r in rs if w in r["err"]]
        return f"{np.mean(v):+.3f}" if v else "-"
    out.append(f"| {codes.get('origin', {}).get(og, og)} | {len(rs)} | {sorted({str(r['instr']) for r in rs})} | "
               f"{sorted({str(r['spin']) for r in rs})} | {sorted({r['w1'] for r in rs})} | {np.median([r['rms'] for r in rs]):.4f} | "
               f"{me(700.0)} | {me(720.0)} | {me(740.0)} |")
(o.HERE / "reports" / "validate_issa.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
