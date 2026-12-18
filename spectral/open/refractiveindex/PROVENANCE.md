# Provenance: RefractiveIndex.INFO database

- Source: <https://github.com/polyanskiy/refractiveindex.info-database>  
- Retrieved from: git https://github.com/polyanskiy/refractiveindex.info-database @ `e6d15e364f70de1cad8a96a20f75689f2fba8b21`
- Retrieval date: 2026-12-18
- Data licence: **CC0-1.0** (evidence: https://github.com/polyanskiy/refractiveindex.info-database/blob/main/LICENSE); commercial use: yes
- Measured or inferred: measured (tabulated) or fitted formula (evaluated, labelled)
- Converted by: `scripts/normalize.py` (lightusd-assets); USD keeps the native samples, the EXR is a common-grid export.
- Spectra converted: 201 (USD `float2[] wavelength:*` attributes).
- Selection: 104 materials chosen by `scripts/normalize.py` (page with the best 400-700 nm coverage, tabulated n and k preferred; list in `SELECTION.md`). Pages given as dispersion formulas (Sellmeier / Cauchy) are evaluated on a 5 nm grid and labelled `formula-evaluated` with their coefficients; they are fits of measured data, not direct measurements.
- Values with |x| < 1e-30 (below float32; extreme k from source tables) written as 0: 887 values.
- EXR: one pixel per channel (`<material>_n`, `<material>_k`), 380-780 nm at 5 nm, linear inside the measured range only; materials that do not cover 380-780 nm are USD-only. Channel names are in `exr/*.channels.json`. Values are n and k (not normalised).
- Limitations: n,k are optical constants, not BSDFs; temperature/medium and film vs bulk are in the source pages (`about.yml`), not copied here.
