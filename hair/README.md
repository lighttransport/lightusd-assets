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
| measured hair (CAVE) | `sh scripts/fetch_cave.sh && .venv/bin/python scripts/validate_cave.py` (needs pillow) | `reports/validate_cave.md`, `model/cave_fit.json` |
| tress render (LightRT mtlxrender) | `.venv/bin/python scripts/render_tress.py <mtlxrender> <work dir>` (scene: `scripts/make_tress.py`) | `reports/render_tress.md` |
| cuticle tilt (MC facets vs Chiang's shifts) | `.venv/bin/python scripts/check_cuticle.py` (fiber_mc's 4th argument: tilt in degrees) | `reports/cuticle_tilt.md` |
| elliptical fibers vs round | `.venv/bin/python scripts/check_ellipse.py` (fiber_mc's 5th argument: aspect) | `reports/ellipse.md` |
| eccentricity correction (`aspect` input: raised internal Fresnel) | `.venv/bin/python scripts/fit_ellipse.py` (then `gen_hair_header.py`) | `model/ellipse_coeffs.json`, `reports/fit_ellipse.md` |
| facet-calibrated cuticle shifts (`facet_shifts` input) | written by `check_cuticle.py` (then `gen_hair_header.py`) | `model/tilt_coeffs.json` |
| tube tress under D65, A, F11 | `.venv/bin/python scripts/render_tress.py <mtlxrender> <work dir> --tubes` (`mtlxrender --hair-tubes 0.00125`) | `reports/render_tress_tubes.md` |
| rendered swatch curve (tubes) | `.venv/bin/python scripts/render_curve.py <mtlxrender> <work dir>` (then `validate_cave.py` uses it) | `model/tress_curve.json` |
| LightRT table | `.venv/bin/python scripts/gen_hair_header.py <lightrt>` (colorimetry from `../skin/scripts/skin_colour.py`) | `<lightrt>/common/light_hair_tables.inc` |

Model: pigments `sigma_a(nm) = c_eu E(nm) + c_ph P(nm) + dye(nm)` (E, P power laws normalised to d'Eon et
al. 2011 at 550 nm, exponents matching their red and blue values within 3%), Chiang's four lobes with the
exact chord extinction of a medulla, and a scattered lobe for the light the medulla and cortex voids scatter
(exact interception times fitted escape probabilities). See `reports/fit.md`.

Data and provenance:
- Pigment constants: d'Eon, Francois, Hill, Letteri, Aubry, "An Energy-Conserving Hair Reflectance Model",
  EGSR 2011, as used by Chiang et al. 2016 and MaterialX `deon_hair_absorption_from_melanin`.
- Measured hair spectra: the CAVE multispectral database, "skin and hair", `hairs_ms` (Columbia University;
  F. Yasuma, T. Mitsunaga, D. Iso, S. K. Nayar, "Generalized Assorted Pixel Camera", IEEE TIP 2010). The
  site states it is "available to the research community" and gives no other licence, so
  `scripts/fetch_cave.sh` downloads it at run time (`data/cave/`, gitignored) and only derived numbers are
  committed. No public measured hair BCSDF data set was found.
