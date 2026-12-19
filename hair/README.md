# LightHairBSDF: biophysical, spectral hair fiber model

A hair fiber Monte Carlo and the closed form LightRT implements (`common/light_hair_spectral.hh`), the hair
counterpart of `../skin`. Lengths are in fiber radii, as Chiang's `sigma_a`.

| step | command | output |
|---|---|---|
| environment | `uv venv .venv && uv pip install --python .venv/bin/python numpy scipy` | `.venv` (gitignored) |
| fiber MC | `cc -O2 -fopenmp mc/fiber_mc.c -o mc/fiber_mc -lm` | `mc/fiber_mc` (gitignored) |
| MC against Chiang (no scatterers) | `.venv/bin/python scripts/check_mc_chiang.py` | `reports/mc_vs_chiang.md` |
| sweep | `.venv/bin/python scripts/sweep.py` (768 cases x 2e5 photons, a few minutes on 16 threads) | `data/mc_sweep.npz` |
| fit | `.venv/bin/python scripts/fit_model.py` | `model/hair_coeffs.json`, `reports/fit.md` |
| LightRT table | `.venv/bin/python scripts/gen_hair_header.py <lightrt>` (colorimetry from `../skin/scripts/skin_colour.py`) | `<lightrt>/common/light_hair_tables.inc` |

Model: pigments `sigma_a(nm) = c_eu E(nm) + c_ph P(nm) + dye(nm)` (E, P power laws normalised to d'Eon et
al. 2011 at 550 nm, exponents matching their red and blue values within 3%), Chiang's four lobes with the
exact chord extinction of a medulla, and a scattered lobe for the light the medulla and cortex voids scatter
(exact interception times fitted escape probabilities). See `reports/fit.md`.

Data and provenance:
- Pigment constants: d'Eon, Francois, Hill, Letteri, Aubry, "An Energy-Conserving Hair Reflectance Model",
  EGSR 2011, as used by Chiang et al. 2016 and MaterialX `deon_hair_absorption_from_melanin`.
- Measured hair spectra: not yet used. The CAVE multispectral "skin and hair" data (Columbia) is the
  candidate; its page returned HTTP 500 and the repository page is JavaScript-only, so its licence and
  download were not resolved. No public measured hair BCSDF data set was found.
