# Provenance: Camera Spectral Sensitivity Database (Jiang et al. 2013)

- Source: <https://zenodo.org/records/3245883>  DOI 10.5281/zenodo.3245883
- Retrieved from: Zenodo record 3245883; files: `camlist&equipment.txt` (sha256 `90fd42186ecb7bc9...`), `camspec_database.txt` (sha256 `32a2700478d4f2b6...`), `urls.txt` (sha256 `0d013f4dbf3c735c...`)
- Retrieval date: 2026-12-18
- Data licence: **CC-BY-NC-SA-4.0** (evidence: https://zenodo.org/records/3245883); commercial use: no
- Measured or inferred: measured (camera system, relative)
- Converted by: `scripts/normalize.py` (lightusd-assets); USD keeps the native samples, the EXR is a common-grid export.
- Spectra converted: 84 (USD `float2[] wavelength:*` attributes).
- Cameras are complete camera systems (lens, filters, sensor), relative sensitivities, not absolute QE and not sensor-only. Use only for noncommercial work under CC BY-NC-SA 4.0 (attribution: Jiang, Liu, Gu, Susstrunk, WACV 2013; share-alike).
- EXR: one pixel per camera channel (`<camera>_R|G|B`), 400-720 nm at 10 nm.
