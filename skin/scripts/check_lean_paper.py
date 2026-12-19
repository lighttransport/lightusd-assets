#!/usr/bin/env python3
"""Check layers_paper2 (the optics of arXiv:2201.10695 as implemented here) against the Lean definitions
MtlxSpec.SkinAliaga2022.{muaEpi, muaDerm, musp, gAniso} of the conformance repository, at random points.
usage: check_lean_paper.py /path/to/materialx-conformance/verif/lean   (runs `lake env lean` there)"""
import pathlib, re, subprocess, sys, tempfile
from fractions import Fraction as F
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_optics as o

lean_dir = pathlib.Path(sys.argv[1])
q = lambda v: F(float(np.asarray(v).ravel()[0])).limit_denominator(10 ** 12)
L = lambda x: f"(({x.numerator}:ℚ)/{x.denominator})"
src = ["import MtlxSpec.Extension.SkinAliaga2022", "open MtlxSpec.SkinAliaga2022"]; ref = []
rng = np.random.default_rng(1)
for _ in range(24):
    nm = float(rng.choice(o.WL)); fm, eu, fb, sat = rng.uniform(0.001, 1, 4)
    def eps(tab):
        return L(q(max(0., np.interp(nm, *tab, left=0., right=0.))))
    hb = f"(hbAbs 150 {eps((o._HB[0], o._HB[2]))} 64500)"
    oxy = f"(hbAbs 150 {eps(o._HB[:2])} 64500)"
    for legacy in (False, True):
        me, se, md, sd = o.layers_paper2(np.array([nm]), fm, eu, fb, sat, legacy=legacy)
        k = L(q(1 if legacy else np.log(10.)))
        bce = f"(scaledAbs {k} (21/100000) {eps(o._BC)} (5368726/10000))"
        bcd = f"(scaledAbs {k} (7/100000) {eps(o._BC)} (5368726/10000))"
        bil = f"(scaledAbs {k} (5/100) {eps(o._BIL)} (58466/100))"
        base = L(q(o.base_mua(nm)))
        src += [f"#eval muaEpi {L(q(fm))} {L(q(eu))} {L(q(o.eumel_mua(nm)))} {L(q(o.paper_pheo_mua(nm)))} {bce} {base}",
                f"#eval muaDerm {L(q(fb))} {L(q(1-sat))} {hb} {oxy} {bil} {bcd} {base}"]
        ref += [me[0], md[0]]
    src += [f"#eval musp (364/10) (48/100) (rayleigh {L(q(nm))}) {L(q((nm / 500) ** -0.22))}",
            f"#eval gAniso {L(q(nm))}"]
    ref += [se[0], o.paper_g(nm)]
with tempfile.NamedTemporaryFile("w", suffix=".lean", delete=True) as f:
    f.write("\n".join(src) + "\n")
    f.flush()
    out = subprocess.run(["lake", "env", "lean", f.name], cwd=lean_dir, capture_output=True, text=True, check=True).stdout
got = [float(F(int(a), int(b) if b else 1)) for a, b in re.findall(r"(-?\d+)(?:\s*/\s*(\d+))?", out)]
assert len(got) == len(ref), (len(got), len(ref))
err = max(abs(g - r) / abs(r) for g, r in zip(got, ref))
print(f"{len(ref)} values, max relative difference {err:.1e}"); sys.exit(0 if err < 1e-12 else 1)
