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
    me, se, md, sd = o.layers_paper2(np.array([nm]), fm, eu, fb, sat)
    c = {k: q(v) for k, v in dict(eu=o.eumel_mua(nm), ph=o.paper_pheo_mua(nm), bce=np.log(10.0)*o.paper_chrom(nm, 2.1e-4, 536.8726, o._BC),
         base=o.base_mua(nm), hb=o.blood_mua(nm, 0.0), hbo2=o.blood_mua(nm, 1.0),
         bil=np.log(10.0)*o.paper_chrom(nm, 0.05, 584.66, o._BIL), bcd=np.log(10.0)*o.paper_chrom(nm, 7e-5, 536.8726, o._BC)).items()}
    src += [f"#eval muaEpi {L(q(fm))} {L(q(eu))} {L(c['eu'])} {L(c['ph'])} {L(c['bce'])} {L(c['base'])}",
            f"#eval muaDerm {L(q(fb))} {L(q(1 - sat))} {L(c['hb'])} {L(c['hbo2'])} {L(c['bil'])} {L(c['bcd'])} {L(c['base'])}",
            f"#eval musp (364/10) (48/100) (rayleigh {L(q(nm))}) {L(q((nm / 500) ** -0.22))}",
            f"#eval gAniso {L(q(nm))}"]
    ref += [me[0], md[0], se[0], o.paper_g(nm)]
with tempfile.NamedTemporaryFile("w", suffix=".lean", delete=False) as f: f.write("\n".join(src) + "\n")
out = subprocess.run(["lake", "env", "lean", f.name], cwd=lean_dir, capture_output=True, text=True, check=True).stdout
got = [float(F(int(a), int(b) if b else 1)) for a, b in re.findall(r"(-?\d+)(?:\s*/\s*(\d+))?", out)]
assert len(got) == len(ref), (len(got), len(ref))
err = max(abs(g - r) / abs(r) for g, r in zip(got, ref))
print(f"{len(ref)} values, max relative difference {err:.1e}"); sys.exit(0 if err < 1e-12 else 1)
