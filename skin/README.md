# Skin subsurface: two-layer Monte Carlo and fitted closed-form model

Biophysical skin model for the spectral LightBSDF subsurface lobe (EXT-004). Epidermis
(melanin, thickness) over a semi-infinite dermis (blood volume fraction, oxygen saturation).

| step | command |
|---|---|
| build MC, env | `cc -O2 -fopenmp mc/skin_mc.c -o mc/skin_mc -lm`; `uv venv .venv && uv pip install --python .venv/bin/python numpy scipy` |
| data | `data/hemoglobin_summary.html` is S. Prahl's table, https://omlc.org/spectra/hemoglobin/summary.html (Gratzer, Kollias); re-fetch with curl |
| sweep | `.venv/bin/python scripts/sweep.py --points 512 --photons 20000 --threads 16` (about 25 min; `--smoke` for a 4-point check) |
| fit | `.venv/bin/python scripts/fit_model.py` -> `model/skin_coeffs.json`, `reports/fit.md` |
| LightRT files | `scripts/gen_skin_header.py` -> `model/skin_tables.inc`; `scripts/gen_skin_vectors.py` -> `model/skin_vectors.inc` |

Model (`scripts/skin_model.py`), rational in the optical coefficients:
`Te = 1/(1+tau+tau^2/2+tau^3/6)`, `tau = P de mu_ae`; `u = mu_ad/(mu_ad+mu_sd)`;
`Rd = R0 (1-u)/(1+K1 u+K2 u^2)`; `rho = Te^2 Rd + B (1-Te^2)(1-u)^2`.

Optical inputs: melanin `6.6e11 lambda^-3.33` cm^-1 (eumelanin, Jacques), pheomelanin a weaker,
flatter law (assumption), bloodless tissue `7.84e8 lambda^-3.255`, blood from the Prahl table at
150 g/l, reduced scattering `a (lambda/500)^-b` (dermis 46 cm^-1, b 1.3; epidermis 55, 1.2: modelling
assumptions, not measurements), g = 0.8, n = 1.40 / 1.38. Reflectance excludes the front-surface
specular term. Not modelled: bilirubin, carotene, pigment in the dermis, hair, lateral
heterogeneity. The NIST skin reflectance set is not used (licence not resolved, see
`spectral/CATALOG.md`); no measured skin spectrum validates the model yet.
The MC and fit are generated; `data/mc_sweep.npz` (210 KB) is committed so the fit reruns.
