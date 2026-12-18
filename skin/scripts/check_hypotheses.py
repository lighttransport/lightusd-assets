#!/usr/bin/env python3
"""Checks, on the shipped tables (LightRT skin_tables.inc) and power laws, the hypotheses of the Lean
monotonicity theorems over 380-780 nm (0.05 nm grid; the blood table is piecewise linear, the laws smooth):
  melanin: eu mu_eu + (1-eu) mu_ph >= mu_base for all eu in [0,1]  (albedo_antitone_melanin, hm)
  blood:   S mu_HbO2 + (1-S) mu_Hb >= kb mu_base for S in [0.5,1]  (albedo_antitone_blood, hbl)
Both are linear in eu and S, so the endpoints suffice. usage: check_hypotheses.py <lightrt>/examples/mtlxrender"""
import pathlib, re, sys
import numpy as np
inc = (pathlib.Path(sys.argv[1]) / "skin_tables.inc").read_text()
arr = lambda name: np.array([float(v.rstrip("f")) for v in re.search(name + r"\[\d+\] = \{([^}]*)\}", inc).group(1).split(",")])
HBO2, HB, C = arr("LBS_SKIN_HBO2"), arr("LBS_SKIN_HB"), arr("LBS_SKIN_COEF")
nm = np.arange(380.0, 780.0001, 0.05)
base = 7.84e8 * nm ** -3.255; eum = 6.6e11 * nm ** -3.33; pheo = 6.6e11 / 3 * 500 ** -3.33 * (nm / 500) ** -2.5
grid = np.arange(380.0, 781.0, 5.0)
o2, hb = np.interp(nm, grid, HBO2), np.interp(nm, grid, HB)
r_mel = min((eum / base).min(), (pheo / base).min())
r_blood = min((o2 / (C[5] * base)).min(), ((0.5 * o2 + 0.5 * hb) / (C[5] * base)).min())
print(f"min over 380-780 nm: melanin / baseline {r_mel:.1f}, blood / (kb baseline) {r_blood:.2f}")
sys.exit(0 if r_mel >= 1 and r_blood >= 1 else 1)
