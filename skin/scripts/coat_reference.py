#!/usr/bin/env python3
"""Coated skin reference for LightBSDF's coat factor (EXT-004).

Compares the coat factor F = skin return under a full clear coat / skin return without a coat:
  - reference: mc/skin_coat.c, air | coat | skin with GGX Smith walks at both interfaces
    (mode 1 physical: the skin interface sees coat_ior / 1.4; mode 2 matched: it keeps 1 / 1.4,
    LightBSDF's assumption), the uncoated reference from the same estimator (mode 0);
  - LightBSDF: mc/lb_coat_dump.c, the hemispherical cosine lobe after the skin correction with coat
    weight 1 (white tint) and 0.
A factor is compared rather than the skin return itself, so the skin model's own angular error
(validate_response.md) cancels and only the coat approximation is measured.
usage: coat_reference.py <LightRT dir> [photons, default 100000]. Writes reports/coat_reference.md and
data/coat_reference.npz (gitignored, small). The generated tables replace everything before a
`Findings` heading; hand-written findings after that heading are kept."""
import json, pathlib, subprocess, sys, tempfile
import numpy as np
from scipy.stats import qmc

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
import skin_optics as o

lightrt = pathlib.Path(sys.argv[1]).resolve()
photons = int(sys.argv[2]) if len(sys.argv) > 2 else 100000
inc = str(lightrt / "examples" / "mtlxrender")
work = pathlib.Path(tempfile.mkdtemp(prefix="coatref"))
mc, lb = work / "skin_coat", work / "lb_coat_dump"
subprocess.run(["cc", "-O2", "-fopenmp", "-I" + inc, str(HERE / "mc" / "skin_coat.c"), "-o", str(mc), "-lm"], check=True)
subprocess.run(["cc", "-O2", "-I" + inc, str(HERE / "mc" / "lb_coat_dump.c"), "-o", str(lb), "-lm"], check=True)
cal = json.loads((HERE / "model" / "skin_calibration.json").read_text())

MUS = [1.0, 0.5, 0.2, 0.08, 1 / 32, 1 / 48, 1 / 64, 1 / 256, 1 / 4096, 1 / 16384]
SKIN_R, COAT_R, COAT_N, NMS = [0.2, 0.55], [0.05, 0.3, 0.7], [1.5, 2.0], [450.0, 650.0]
skins = []
for a, b, c, d, e in qmc.Sobol(5, seed=4242).random_base2(2):
    skins.append((.002 * 200 ** a, b, 10 + 140 * c, .002 * 40 ** d, .5 + .5 * e))

rows = [(si, nm, rs, mu, rc, nc) for si in range(len(skins)) for nm in NMS for rs in SKIN_R for mu in MUS
        for rc in COAT_R for nc in COAT_N]

def mc_run(lines):
    out = subprocess.run([str(mc)], input="\n".join(lines) + "\n", text=True, capture_output=True, check=True).stdout
    return np.array([[float(v) for v in l.split()] for l in out.strip().split("\n")])

# uncoated MC rows are shared by all coat settings
bare_keys = sorted({(si, nm, rs, mu) for si, nm, rs, mu, _, _ in rows})
def mc_line(si, nm, rs, mu, rc, nc, mode, seed):
    fm, eu, de, fb, sat = skins[si]
    coeff = o.layers_cal(nm, fm, eu, fb, sat, cal["kb"], cal["ad"], cal["vd"])
    return " ".join(map(str, [photons, seed, rs, mu, de * 1e-4, *coeff, rc, nc, mode]))
bare = mc_run([mc_line(*k, 0.3, 1.5, 0, 700000 + j) for j, k in enumerate(bare_keys)])
bare = {k: bare[j] for j, k in enumerate(bare_keys)}
phys = mc_run([mc_line(*r, 1, 710000 + j) for j, r in enumerate(rows)])
matched = mc_run([mc_line(*r, 2, 760000 + j) for j, r in enumerate(rows)])
lbin = "\n".join(" ".join(map(str, [nm, *skins[si], rs, mu, rc, nc])) for si, nm, rs, mu, rc, nc in rows) + "\n"
lbo = np.array([[float(v) for v in l.split()] for l in
                subprocess.run([str(lb)], input=lbin, text=True, capture_output=True, check=True).stdout.strip().split("\n")])

R = np.array(rows)
b_mc = np.array([bare[(si, nm, rs, mu)][0] for si, nm, rs, mu, _, _ in rows])
b_sq = np.array([bare[(si, nm, rs, mu)][1] for si, nm, rs, mu, _, _ in rows])
def factor(num, num_sq, den, den_sq):
    f = np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)
    # standard error of a ratio of two independent means
    vn = np.maximum(num_sq - num ** 2, 0) / photons
    vd = np.maximum(den_sq - den ** 2, 0) / photons
    se = np.abs(f) * np.sqrt(vn / np.maximum(num, 1e-30) ** 2 + vd / np.maximum(den, 1e-30) ** 2)
    return f, se
F_phys, se_phys = factor(phys[:, 0], phys[:, 1], b_mc, b_sq)
F_match, se_match = factor(matched[:, 0], matched[:, 1], b_mc, b_sq)
F_lb = np.where(lbo[:, 0] > 0, lbo[:, 1] / np.where(lbo[:, 0] > 0, lbo[:, 0], 1), np.nan)
np.savez(HERE / "data" / "coat_reference.npz", rows=R, skins=np.array(skins), bare=b_mc, bare_sq=b_sq,
         phys=phys, matched=matched, lb=lbo, photons=photons)

def band(mask):
    out = []
    for name, F, se in [("physical", F_phys, se_phys), ("matched ior", F_match, se_match)]:
        ok = mask & np.isfinite(F) & np.isfinite(F_lb)
        d = F_lb[ok] - F[ok]
        out.append(f"{np.sqrt(np.mean(d ** 2)):.3f} / {np.mean(d):+.3f} (MC se {np.median(se[ok]):.3f})")
    # Energy-weighted statistics: each case weighted by its uncoated return, so very dark
    # cases (whose ratios are noisy) do not dominate the aggregate.
    ok = mask & np.isfinite(F_phys) & np.isfinite(F_lb)
    w = b_mc[ok] / np.sum(b_mc[ok])
    d = F_lb[ok] - F_phys[ok]
    weighted = f"{np.sqrt(np.sum(w * d ** 2)):.3f} / {np.sum(w * d):+.3f}"
    okp = mask & np.isfinite(F_phys)
    return [out[0], weighted, out[1]], np.mean(F_phys[okp]), np.mean(F_lb[mask & np.isfinite(F_lb)])

mu = R[:, 3]
lines = ["# Coat factor against a coated skin reference\n",
         f"`scripts/coat_reference.py`, {photons} photons per case, {len(rows)} coated cases: {len(skins)} skins "
         f"(Sobol over melanin, eumelanin, epidermis, blood, oxygen) x {NMS} nm x skin roughness {SKIN_R} x "
         f"coat roughness {COAT_R} x coat ior {COAT_N} x view cosines {[round(m, 6) for m in MUS]}.\n",
         "Coat factor F = skin return under a full clear coat / skin return without a coat (both from the "
         "same side). MC: `mc/skin_coat.c` (air | coat | skin, GGX Smith walks at both rough interfaces); "
         "LightBSDF: `mc/lb_coat_dump.c` (coat weight 1, white tint). The skin model's own angular error "
         "cancels in the ratio.\n",
         "| view cosine | mean F, MC physical | mean F, LightBSDF | LightBSDF - physical: RMS / mean | bare-weighted RMS / mean | LightBSDF - matched ior: RMS / mean |",
         "|---|---|---|---|---|---|"]
for m in MUS:
    (p, wp, q), fp, fl = band(np.isclose(mu, m))
    lines.append(f"| {m:.6g} | {fp:.3f} | {fl:.3f} | {p} | {wp} | {q} |")
for name, mask in [("on the strip [1/16384, 1/32]", (mu >= 1 / 16384 - 1e-12) & (mu <= 1 / 32 + 1e-12)),
                   ("above the strip", mu > 1 / 32 + 1e-12)]:
    (p, wp, q), fp, fl = band(mask)
    lines.append(f"| **{name}** | {fp:.3f} | {fl:.3f} | {p} | {wp} | {q} |")
lines += ["", "By coat roughness and ior (all view cosines):", "",
          "| coat roughness | coat ior | LightBSDF - physical: RMS / mean | bare-weighted RMS / mean | LightBSDF - matched: RMS / mean |",
          "|---|---|---|---|---|"]
for rc in COAT_R:
    for nc in COAT_N:
        (p, wp, q), _, _ = band(np.isclose(R[:, 4], rc) & np.isclose(R[:, 5], nc))
        lines.append(f"| {rc} | {nc} | {p} | {wp} | {q} |")
report = HERE / "reports" / "coat_reference.md"
text = "\n".join(lines) + "\n"
if report.exists():
    old = report.read_text()
    marker = "\nFindings"
    if marker in old:
        text += "\n" + old[old.index(marker):].lstrip("\n")
report.write_text(text)
print(text)
