#!/usr/bin/env python3
"""LightRT's compiled skin profile (regression and anchoring), anchoring, strip pass, coat pass and interface F0 against the Lean binary32
evaluators and exact models of MtlxSpec.Extension.LightBsdfSkinCompiled, LightBsdfSkinCompiledProfile and
LightBsdfSkinCompiledTight.
usage: check_lean_compiled.py <lightrt>/examples/mtlxrender <conformance>/verif/lean [n] [seed]
Builds tests/skin_compiled_dump.c (ISO float, -ffp-contract=off), replays every row through `profile32`, `anchored32`,
`stripPass32`, `coat32` and `skinF032`, and requires bit-identical results; then reports the largest
difference from the exact models (`profileQ`, `anchored`, `stripC` with `prevQ`, `coatC`, `skinF0`) against the bounds
proved there. Exits non-zero on any mismatch or bound violation."""
import pathlib, subprocess, sys, tempfile
from fractions import Fraction as F
mr, lean = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
n = sys.argv[3] if len(sys.argv) > 3 else "256"; seed = sys.argv[4] if len(sys.argv) > 4 else "1"
exe = pathlib.Path(tempfile.mkdtemp()) / "skin_compiled_dump"
subprocess.run(["cc", "-std=c11", "-O2", "-ffp-contract=off", f"-I{mr}", str(mr / "tests" / "skin_compiled_dump.c"),
                "-o", str(exe), "-lm"], check=True)
rows = [l.split() for l in subprocess.run([str(exe), n, seed], capture_output=True, text=True, check=True).stdout.splitlines()]
L = lambda h: (lambda q: f"({q.numerator}/{q.denominator} : ℚ)")(F(float.fromhex(h)))
calls = []
for r in rows:
    k, v = r[0], [L(h) for h in r[1:-1]]
    if k == "A": calls.append(f"pr (anchored32 {' '.join(v)}) (anchored {' '.join(v)})")
    if k == "S": calls.append(f"pr (stripPass32 {' '.join(v)}) (stripC {' '.join(v)} (prevQ {' '.join(v[:3])}))")
    if k == "C": calls.append(f"pr (coat32 {' '.join(v)}) (coatC {' '.join(v)})")
    if k == "P": calls.append(f"pr (profile32 {' '.join(v)}) (profileQ {' '.join(v)})")
    if k == "F": calls.append(f"pr (skinF032 {' '.join(v)}) (skinF0 {' '.join(v)})")
src = ["import MtlxSpec.Extension.LightBsdfSkinCompiledTight", "set_option maxRecDepth 100000",
       "open MtlxSpec.LightBsdfSkinCompiled MtlxSpec.LightBsdfSkinResponse",
       'def pr (x y : ℚ) : IO Unit := IO.println s!"{x.num} {x.den} {y.num} {y.den}"']
for i in range(0, len(calls), 16):   # small do blocks keep the elaborator within its recursion depth
    src += [f"def chunk{i} : IO Unit := do"] + ["  " + c for c in calls[i:i + 16]] + [f"#eval chunk{i}"]
with tempfile.NamedTemporaryFile("w", suffix=".lean") as f:
    f.write("\n".join(src) + "\n")
    f.flush()
    out = subprocess.run(["lake", "env", "lean", f.name], cwd=lean, capture_output=True, text=True, check=True).stdout.split("\n")
out = [l.split() for l in out if l]
if len(out) != len(rows):
    raise ValueError("C and Lean must return one result per input")
# proved in LightBsdfSkinCompiled{,Profile,Tight}: profile32_error_tight, anchored32_error, stripPass32_error_tight,
# coat32_error_tight, skinF032_error
bound = {"P": F(9625, 16777216), "A": F(4986223, 17179869184), "S": F(47107, 17179869184), "C": F(122891, 34359738368), "F": F(225297, 68719476736)}
name = {"P": "whole profile", "A": "anchoring", "S": "strip pass", "C": "coat pass", "F": "interface F0"}
ok = True
for k in "PASCF":
    sel = [(r, o) for r, o in zip(rows, out) if r[0] == k]
    same = sum(F(float.fromhex(r[-1])) == F(int(o[0]), int(o[1])) for r, o in sel)
    err = max(abs(F(float.fromhex(r[-1])) - F(int(o[2]), int(o[3]))) for r, o in sel)
    ok &= same == len(sel) and err <= bound[k]
    print(f"{name[k]}: {same}/{len(sel)} bit-identical, max |C - exact| {float(err):.3e} (proved {float(bound[k]):.3e})")
sys.exit(0 if ok else 1)
