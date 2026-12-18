# Skin subsurface: two-layer Monte Carlo and fitted closed-form model

Biophysical skin model for the spectral LightBSDF subsurface lobe (EXT-004). Epidermis
(melanin, thickness) over a semi-infinite dermis (blood volume fraction, oxygen saturation).

| step | command |
|---|---|
| build MC, env | `cc -O2 -fopenmp mc/skin_mc.c -o mc/skin_mc -lm`; `uv venv .venv && uv pip install --python .venv/bin/python numpy scipy` |
| data | `data/hemoglobin_summary.html` is S. Prahl's table, https://omlc.org/spectra/hemoglobin/summary.html (Gratzer, Kollias); re-fetch with curl |
| sweep (version 2) | `.venv/bin/python scripts/sweep_calib.py` (640 points x 21 wavelengths over the skin parameters and the optics knobs kb, ad; about 35 min on 16 threads) |
| fit | `.venv/bin/python scripts/fit_model.py` -> `model/skin_coeffs.json`, `reports/fit.md` |
| calibrate on NIST | `scripts/fetch_nist.sh && .venv/bin/python scripts/calibrate_nist.py` -> `model/skin_calibration.json`, `reports/calibrate_nist.md` |
| LightRT files | `scripts/gen_skin_header.py` -> `model/skin_tables.inc`; `scripts/gen_skin_vectors.py` (fresh MC at the calibrated optics) -> `model/skin_vectors.inc` |

Model (`scripts/skin_model.py`, version 2), rational in tau and v:
`Te = 1/(1+tau+tau^2/2+tau^3/6)`, `tau = P de mu_ae`; `v = sqrt(mu_ad/(mu_ad+mu_sd))` (diffusion variable);
`Rd = R0 (1-v)/(1+K1 v+K2 v^2)`; `rho = Te^2 Rd + B (1-Te^2)(1-v)^2`. The dermis uses the calibrated
optics: bloodless absorption scaled by kb = 0.570, reduced scattering ad (l/500)^-1.3 with ad = 86.0 cm^-1.

Optical inputs: melanin `6.6e11 lambda^-3.33` cm^-1 (eumelanin, Jacques), pheomelanin a weaker,
flatter law (assumption), bloodless tissue `7.84e8 lambda^-3.255`, blood from the Prahl table at
150 g/l, epidermal reduced scattering 55 (lambda/500)^-1.2 cm^-1 (assumption), g = 0.8, n = 1.40 / 1.38.
Reflectance excludes the front-surface specular term. Not modelled: bilirubin, carotene, pigment in the
dermis, hair, subcutis, lateral heterogeneity.

## Validation

| check | command | report |
|---|---|---|
| measured skin: NIST reference set (100 subjects, forearm, 8/h) | `scripts/fetch_nist.sh && .venv/bin/python scripts/validate_nist.py` | `reports/validate_nist.md` |
| the model of Aliaga, Hery, Xia, arXiv:2201.10695, simulated as described (flatland walk, its optics incl. bilirubin and beta-carotene, its ranges) | `cc -O2 -fopenmp mc/skin_mc2d.c -o mc/skin_mc2d -lm && .venv/bin/python scripts/sweep_paper.py --faithful && .venv/bin/python scripts/validate_paper.py` | `reports/validate_paper.md` |
| the paper's optics in Python against the Lean definitions (`MtlxSpec.SkinAliaga2022`) | `.venv/bin/python scripts/check_lean_paper.py <conformance>/verif/lean` | prints the largest relative difference |

Version 1 (u form, uncalibrated optics, `data/mc_sweep.npz`) failed against the NIST set: median per-subject
RMS 0.055, 0.07-0.09 too dark at 680-780 nm (`reports/validate_nist.md`; `validate_paper.md` also refers to
version 1). Version 2 replaces u by the diffusion variable v and calibrates kb and ad on 50 random NIST
subjects; on the other 50 the median per-subject RMS is 0.025 (max 0.032) and the red is predicted from a
400-650 nm fit with median RMS 0.024 (`reports/calibrate_nist.md`). The remaining error is structured
(0.065 too dark at 420 nm) and also present in the MC itself, so it belongs to the two-layer structure.

NIST data: P. Y. Barnes, D. Allen, B. K. Tsai, "Reference data set of human skin reflectance", J. Res. NIST
122, 26 (2017), doi:10.6028/jres.122.026, https://opendata.nist.gov/1832_Data_JResNIST_skinrefl%20v3.txt. Works of
NIST employees are not subject to copyright in the US (17 U.S.C. 105); NIST grants worldwide rights to copy,
modify and distribute, asks for acknowledgement and a notice on modified works
(https://www.nist.gov/open/license). The file is fetched, not committed; the validation resamples it to 5 nm,
380-780 nm.

The MC and fit are generated; `data/mc_sweep.npz` (210 KB) is committed so the fit reruns.

Bilirubin and beta-carotene molar extinction: `data/photochemcad_119-abs.txt` (bilirubin in chloroform) and
`data/photochemcad_041-abs.txt` (beta-carotene in hexane), PhotochemCAD 2.1a as published by S. Prahl,
https://omlc.org/spectra/PhotochemCAD/. The tables contain small negative values (noise); they are clamped to 0.
