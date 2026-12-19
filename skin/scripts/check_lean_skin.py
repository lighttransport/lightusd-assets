#!/usr/bin/env python3
"""LightRT skin.h against the Lean model and a double-precision reference.
usage: check_lean_skin.py <lightrt>/examples/mtlxrender <conformance>/verif/lean [n]
(a) closed form: skin.h's float albedo vs the exact Lean `albedo fittedCoef tau v` at skin.h's own tau, v
(b) whole pipeline: skin.h (float, powf, sqrtf, table interpolation) vs the same formulas in double
(c) the errors of skin.h's tau (relative) and v (absolute) against the double reference: the e and dv that Lean
    `skin_input_error` turns into an albedo bound
Prints the largest absolute differences; exits non-zero above 74 * 2^-24 (a) or 1e-4 (b)."""
import pathlib, re, subprocess, sys, tempfile
from fractions import Fraction as F
import numpy as np
mr, lean = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); n = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
exe = pathlib.Path(tempfile.mkdtemp()) / "skin_dump"
subprocess.run(["cc", "-O2", "-ffp-contract=off", f"-I{mr}", str(mr / "tests" / "skin_dump.c"), "-o", str(exe), "-lm"], check=True)
rows = [[float.fromhex(x) for x in l.split()] for l in subprocess.run([str(exe), str(n), "7"], capture_output=True, text=True, check=True).stdout.split("\n") if l]
inc = (mr / "skin_tables.inc").read_text()
arr = lambda name: np.array([float(v.rstrip("f")) for v in re.search(name + r"\[\d+\] = \{([^}]*)\}", inc).group(1).split(",")])
HBO2, HB, C = arr("LBS_SKIN_HBO2"), arr("LBS_SKIN_HB"), arr("LBS_SKIN_COEF")

# (a) Lean, exact
src = ["import MtlxSpec.Extension.LightBsdfSkin", "open MtlxSpec.LightBsdfSkin"]
L = lambda x: f"(({F(x).numerator}:ℚ)/{F(x).denominator})"
src += [f"#eval albedo fittedCoef {L(r[6])} {L(r[7])}" for r in rows]
with tempfile.NamedTemporaryFile("w", suffix=".lean") as f:
    f.write("\n".join(src) + "\n")
    f.flush()
    out = subprocess.run(["lake", "env", "lean", f.name], cwd=lean, capture_output=True, text=True, check=True).stdout.replace("/\n", "/").splitlines()
if len(out) != len(rows) or len(rows) != n:
    raise ValueError("C and Lean must return one result per input")
# Subtract as rationals before conversion. Lean's Float printer rounds to six decimals.
ea = float(max(abs(F(o.replace(" ", "")) - F(r[8])) for o, r in zip(out, rows)))

# (b) double reference of the whole pipeline
def ref(fm, eu, de, fb, s, nm):
    d = min(max(nm - 380, 0), 400); i = min(int(d / 5), 79); fr = (d - 5 * i) / 5
    blood = s * (HBO2[i] * (1 - fr) + HBO2[i + 1] * fr) + (1 - s) * (HB[i] * (1 - fr) + HB[i + 1] * fr)
    base = 7.84e8 * nm ** -3.255; eum = 6.6e11 * nm ** -3.33; pheo = 6.6e11 / 3 * 500 ** -3.33 * (nm / 500) ** -2.5
    mua_e = fm * (eu * eum + (1 - eu) * pheo) + (1 - fm) * base
    x = blood * C[7]; blood = blood * ((-np.expm1(-x) / x) if x > 0 else 1.0)   # packaging, exact in double
    mua_d = fb * blood + (1 - fb) * C[5] * base; musp = C[6] * (nm / 500) ** -1.3
    tau = C[0] * de * 1e-4 * mua_e; v = (mua_d / (mua_d + musp)) ** 0.5
    te = 1 / (1 + tau + tau * tau / 2 + tau ** 3 / 6); t2 = te * te
    return min(max(t2 * C[1] * (1 - v) / (1 + C[2] * v + C[3] * v * v) + C[4] * (1 - t2) * (1 - v) ** 2, 0), 1), tau, v
R = [ref(*r[:6]) for r in rows]
eb = max(abs(q[0] - r[8]) for q, r in zip(R, rows))
# (c) the inputs of the closed form: relative error of tau, absolute error of v (Lean skin_input_error's e and dv)
et = max(abs(r[6] / q[1] - 1) for q, r in zip(R, rows) if q[1] > 0); ev = max(abs(r[7] - q[2]) for q, r in zip(R, rows))
print(f"inputs: tau relative error max {et:.2e}, v absolute error max {ev:.2e}")
print(f"{len(rows)} samples: closed form float vs Lean exact max |d| {ea:.2e}; whole pipeline float vs double max |d| {eb:.2e}")
sys.exit(0 if ea <= 74 * 2**-24 and eb < 1e-4 else 1)
