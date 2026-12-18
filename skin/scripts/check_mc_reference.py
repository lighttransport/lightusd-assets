#!/usr/bin/env python3
"""Check mc/skin_mc (built with -DN_DER=1.40 as mc/skin_mc_paper, so both layers match) against Prahl's
adding-doubling (iadpython) on a homogeneous, effectively semi-infinite slab, n = 1.4, g = 0.8.
Normal incidence: MC R_n vs UR1 - r_s(0); diffuse (Lambertian) incidence: MC R_l vs URU - r_s,diffuse.
Writes reports/mc_reference.md."""
import pathlib, subprocess, sys
import numpy as np
import iadpython as iad
H = pathlib.Path(__file__).resolve().parent.parent
n, g, musp = 1.4, 0.8, 40.0
mus = musp / (1 - g)
def fres(ci, n1=1.0, n2=n):
    st2 = (n1 / n2) ** 2 * (1 - ci ** 2)
    if st2 >= 1: return 1.0
    ct = np.sqrt(1 - st2); rs = (n1 * ci - n2 * ct) / (n1 * ci + n2 * ct); rp = (n1 * ct - n2 * ci) / (n1 * ct + n2 * ci)
    return 0.5 * (rs * rs + rp * rp)
mu = np.linspace(0, 1, 200001)[1:]
r_diff = float(np.trapezoid([2 * m * fres(m) for m in mu], mu))   # hemispherical (cosine-weighted) average
rows, lines = [], []
for a in (0.5, 0.8, 0.9, 0.95, 0.99, 0.995, 0.999):
    mua = mus * (1 - a) / a
    s = iad.Sample(a=a, b=2000.0 if a < 0.999 else 20000.0, g=g, d=1.0, n=n, n_above=1.0, n_below=1.0, quad_pts=32)
    ur1, ut1, uru, utu = s.rt()
    rows.append((a, mua, float(ur1) - fres(1.0), float(uru) - r_diff))
    lines.append(f"{mua:.6g} {musp} {mua:.6g} {musp} 0.005 {g} {g}")
out = subprocess.run([str(H / "mc" / "skin_mc_paper"), "400000", "3", "16"], input="\n".join(lines) + "\n",
                     capture_output=True, text=True, check=True).stdout.split("\n")
rep = ["# 3D MC against adding-doubling (iadpython)\n",
       f"Homogeneous slab (both MC layers equal, n 1.4, g 0.8, mu_s' 40 cm^-1), semi-infinite; specular reflection removed "
       f"(r_s(0) {fres(1.0):.4f}, diffuse {r_diff:.4f}). MC: 400000 packets per case, 3 sigma below 0.003.\n",
       "| albedo | normal: MC / AD | diffuse: MC / AD |\n|---|---|---|"]
worst = 0
for (a, mua, rn_ad, rl_ad), l in zip(rows, out):
    rn, rl, _ = map(float, l.split())
    worst = max(worst, abs(rn - rn_ad), abs(rl - rl_ad))
    rep.append(f"| {a} | {rn:.4f} / {rn_ad:.4f} | {rl:.4f} / {rl_ad:.4f} |")
rep.append(f"\nLargest difference {worst:.4f}.")
(H / "reports" / "mc_reference.md").write_text("\n".join(rep) + "\n"); print("\n".join(rep))

# ---- two layers: epidermis (thickness d, absorbing) over a thick dermis, both n 1.4 -----------------
def two_layer_ad(mua_e, musp_e, d_e, mua_d, musp_d):
    def layer(mua, musp, d):
        ms = musp / (1 - g); s = iad.Sample(a=ms / (ms + mua), b=(ms + mua) * d, g=g, d=d, n=n, n_above=1.0, n_below=1.0, quad_pts=32)
        s.update_quadrature(); return s
    se, sd = layer(mua_e, musp_e, d_e), layer(mua_d, musp_d, 50.0)
    Re, Te = iad.simple_layer_matrices(se); Rd, Td = iad.simple_layer_matrices(sd)
    R02, R20, T02, T20 = iad.add_layers(se, Re, Re, Te, Te, Rd, Rd, Td, Td)
    R01, R10, T01, T10 = iad.start.boundary_layer(se, top=True)
    R, _, T, _ = iad.add_slide_above(se, R01, R10, T01, T10, R02, R20, T02, T20)
    ur1, _, uru, _ = se.UX1_and_UXU(R, T)
    return float(ur1) - fres(1.0), float(uru) - r_diff
cases = [(20, 55, 0.006, 0.5, 40), (100, 55, 0.006, 0.5, 40), (300, 55, 0.01, 2.0, 40), (50, 55, 0.003, 10.0, 60),
         (10, 60, 0.015, 0.2, 86), (200, 50, 0.002, 30.0, 50)]
lines = [f"{c[0]} {c[1]} {c[3]} {c[4]} {c[2]} {g} {g}" for c in cases]
out = subprocess.run([str(H / "mc" / "skin_mc_paper"), "400000", "4", "16"], input="\n".join(lines) + "\n",
                     capture_output=True, text=True, check=True).stdout.split("\n")
rep += ["\n## Two layers\n", "| mu_a,e / mu_s',e / d_e cm / mu_a,d / mu_s',d | normal: MC / AD | diffuse: MC / AD |", "|---|---|---|"]
w2 = 0
for c, l in zip(cases, out):
    rn, rl, _ = map(float, l.split()); an, al = two_layer_ad(*[c[0], c[1], c[2], c[3], c[4]])
    w2 = max(w2, abs(rn - an), abs(rl - al))
    rep.append(f"| {c[0]} / {c[1]} / {c[2]} / {c[3]} / {c[4]} | {rn:.4f} / {an:.4f} | {rl:.4f} / {al:.4f} |")
rep.append(f"\nLargest difference {w2:.4f}.")
(H / "reports" / "mc_reference.md").write_text("\n".join(rep) + "\n"); print("\n".join(rep[-10:]))
