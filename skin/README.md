# Skin subsurface: two-layer Monte Carlo and fitted closed-form model

Biophysical skin model for the spectral LightBSDF subsurface lobe (EXT-004). Epidermis
(melanin, thickness) over a semi-infinite dermis (blood volume fraction, oxygen saturation).

| step | command |
|---|---|
| build MC, env | `cc -O2 -fopenmp mc/skin_mc.c -o mc/skin_mc -lm`; `uv venv .venv && uv pip install --python .venv/bin/python numpy scipy` |
| data | `data/hemoglobin_summary.html` is S. Prahl's table, https://omlc.org/spectra/hemoglobin/summary.html (Gratzer, Kollias); not committed: fetch with `scripts/fetch_hemoglobin.sh` before running the scripts |
| sweep (version 2) | `.venv/bin/python scripts/sweep_calib.py` (640 points x 21 wavelengths over the skin parameters and the optics knobs kb, ad; about 35 min on 16 threads) |
| fit | `.venv/bin/python scripts/fit_model.py` -> `model/skin_coeffs.json`, `reports/fit.md` |
| calibrate on NIST | `scripts/fetch_nist.sh && .venv/bin/python scripts/calibrate_nist.py --vd 15 --ad-max 200` -> `model/skin_calibration.json`, `reports/calibrate_nist.md` (`--no-write` to only score a vessel diameter, `--seed N` for another split) |
| LightRT files | `scripts/gen_skin_header.py` -> `model/skin_tables.inc` (C, with CUDA device copies) and `model/skin_tables.glsl`; `scripts/gen_skin_vectors.py` (fresh MC at the calibrated optics) -> `model/skin_vectors.inc` |
| RGB -> skin | `.venv/bin/python scripts/fit_priors.py` (prior from the NIST training half), then `.venv/bin/python scripts/skin_from_rgb.py albedo.png out/ --lightrt <lightrt>/examples/mtlxrender [--camera ../physlight/usd/camera_X.usda] [--stack2exr ../spectral/.cache/stack2exr]` -> parameter maps, `spectrum.f32`, reflective spectral EXR |

Model (`scripts/skin_model.py`, version 2 form, calibration v3), rational in tau and v:
`Te = 1/(1+tau+tau^2/2+tau^3/6)`, `tau = P de mu_ae`; `v = sqrt(mu_ad/(mu_ad+mu_sd))` (diffusion variable);
`Rd = R0 (1-v)/(1+K1 v+K2 v^2)`; `rho = Te^2 Rd + B (1-Te^2)(1-v)^2`. The dermis uses the calibrated
optics: bloodless absorption scaled by kb = 0.360, reduced scattering ad (l/500)^-1.3 with ad = 64.0 cm^-1, and blood
in vessels of diameter vd = 15 um, absorbing mu (1 - exp(-mu vd)) / (mu vd) (packaging).

Optical inputs: melanin `6.6e11 lambda^-3.33` cm^-1 (eumelanin, Jacques), pheomelanin a weaker,
flatter law (assumption), bloodless tissue `7.84e8 lambda^-3.255`, blood from the Prahl table at
150 g/l, epidermal reduced scattering 55 (lambda/500)^-1.2 cm^-1 (assumption), g = 0.8, n = 1.40 / 1.38.
Reflectance excludes the front-surface specular term. Not modelled: bilirubin, carotene, pigment in the
dermis, hair, subcutis, lateral heterogeneity.

## Validation

| check | command | report |
|---|---|---|
| measured skin: NIST reference set (100 subjects, forearm, 8/h) | `scripts/fetch_nist.sh && .venv/bin/python scripts/validate_nist.py` | `reports/validate_nist.md` |
| ISSA (second validation, full archive, anchored kernel at roughness 0.3) | `sh scripts/fetch_issa.sh && .venv/bin/python -I scripts/validate_issa.py 12 --all --jobs 16` (needs openpyxl; data not committed, no licence stated; drop `--all` for the 75-record sample) | `reports/validate_issa.md` (15,256 records: median RMS 0.0139, p90 0.0311; NIST 0.0123) |
| the model of Aliaga, Hery, Xia, arXiv:2201.10695, reconstructed with decadic extinction (flatland walk, its optics incl. bilirubin and beta-carotene, its ranges) | `cc -O2 -fopenmp mc/skin_mc2d.c -o mc/skin_mc2d -lm && .venv/bin/python scripts/sweep_paper.py --faithful && .venv/bin/python scripts/validate_paper.py` | `reports/validate_mc_flat.md` |
| the paper's optics in Python against the Lean definitions (`MtlxSpec.SkinAliaga2022`) | `.venv/bin/python scripts/check_lean_paper.py <conformance>/verif/lean` | prints the largest relative difference |
| LightRT `skin.h` against the Lean closed form and a double reference | `.venv/bin/python scripts/check_lean_skin.py <lightrt>/examples/mtlxrender <conformance>/verif/lean` | prints max differences |
| LightRT's compiled anchoring, strip pass, coat pass and interface F0 against the Lean binary32 evaluators (`LightBsdfSkinCompiled`) | `python3 -I scripts/check_lean_compiled.py <lightrt>/examples/mtlxrender <conformance>/verif/lean [n] [seed]` | requires bit-identical rows; prints max differences from the exact models and the proved bounds |
| the Lean monotonicity hypotheses on the shipped tables | `.venv/bin/python scripts/check_hypotheses.py <lightrt>/examples/mtlxrender` | prints the ratios |
| the MC against adding-doubling (iadpython) | `.venv/bin/python scripts/check_mc_reference.py` | `reports/mc_reference.md` |
| colour error on the NIST test half (D65, D50, A, F2, F11) | `.venv/bin/python scripts/colour_nist.py <lightrt>/examples/mtlxrender` | `reports/colour_nist.md` |
| calibration and fit uncertainty | `calibrate_nist.py --seed 1..5 --vd 15 --ad-max 200`; `.venv/bin/python scripts/bootstrap_fit.py` | `reports/calibration_uncertainty.md`, `reports/bootstrap_fit.md` |
| RGB -> parameters -> spectrum on the NIST test half; synthetic round trip | `.venv/bin/python scripts/validate_rgb.py <lightrt>/examples/mtlxrender ../physlight`; `LIGHTRT_MTLXRENDER=... .venv/bin/python -m pytest -q tests` | `reports/validate_rgb.md` |
| ranking against arXiv:2201.10695 by direct MC fits (no closed form) | `.venv/bin/python scripts/rank_models_mc.py 8 4000` | `reports/rank_models_mc_decadic.md` |
| skin structure (3 and 4 layers) and blood packaging, direct MC fits | `cc -O2 -fopenmp mc/skin_mcn.c -o mc/skin_mcn -lm && .venv/bin/python scripts/structure_probe.py 6 4000 [2L,2P packaging_probe.md]` | `reports/structure_probe.md`, `reports/packaging_probe.md` |
| presets rendered by `mtlxrender --spectral` | `.venv/bin/python scripts/render_presets.py <lightrt>/examples/mtlxrender 1024` (needs OpenEXR in the venv) | `reports/render_presets.md` |
| historical exit radius fit | `.venv/bin/python scripts/fit_radius.py` | `model/skin_radius.json`, `reports/fit_radius.md` |
| skin diffusion across a shadow edge (`mtlxrender --spectral --sss-walk`) | `.venv/bin/python scripts/render_diffusion.py <lightrt>/examples/mtlxrender 256` | `reports/render_diffusion.md` |
| angular response with vessel packaging | `.venv/bin/python -I scripts/angular_v3.py` | `reports/angular_v3.md` |
| coat factor under a full clear coat against a coated MC (air, coat, skin; GGX walks at both interfaces) | `.venv/bin/python -I scripts/coat_reference.py <lightrt> 100000` (builds `mc/skin_coat.c` and `mc/lb_coat_dump.c`; about 20 min on 16 threads; default 100000) | `reports/coat_reference.md` |

Version 1 (u form, uncalibrated optics, `data/mc_sweep.npz`) failed against the NIST set: median per-subject
RMS 0.055, 0.07-0.09 too dark at 680-780 nm (`reports/validate_nist.md`; `validate_paper.md` also refers to
version 1). Version 2 replaces u by the diffusion variable v and calibrates kb and ad on 50 random NIST
subjects; on the other 50 the median per-subject RMS is 0.025 (max 0.032) and the red is predicted from a
400-650 nm fit with median RMS 0.024 (`reports/calibrate_nist.md`). The remaining error is structured
(0.065 too dark at 420 nm) and also present in the MC itself. A three- or four-layer structure does not remove
it (`reports/structure_probe.md`; a subcutaneous fat layer on the packaged model, 20 subjects in
`reports/structure_probe_packaged20.md`: median RMS 0.0175 vs 0.0167, rejected); blood confined in vessels does (`reports/packaging_probe.md`). Calibration v3
adds packaging with a 15 um vessel diameter: held-out median RMS 0.012, max 0.023, 420 nm error -0.007.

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

### Aliaga comparison variants

Use the commands above from this directory with Python isolated mode (`python -I`).
Recompile the flatland executable before sweeping. It emits only internal diffuse albedo.
The saved field is `diffuse`. Normal incidence, Lambertian external incidence and exit
radius belong to the separate 3D simulation.

The [β-carotene](https://omlc.org/spectra/PhotochemCAD/html/041.html) and
[bilirubin](https://omlc.org/spectra/PhotochemCAD/html/119.html) tables give molar
extinction. We interpret these as [decadic absorbance](https://goldbook.iupac.org/terms/view/B00626)
and multiply ε p/w by ln(10). The headers do not independently specify the log base.
Hb retains the rounded 2.303. Use `sweep_paper.py --faithful --legacy` for the previous
minor pigment treatment. The validator reads the convention from the archive and also
accepts the old `--input data/mc_paper2.npz`. Historical reports `validate_paper.md`
and `rank_models_mc.md` use the previous convention.

For §3.2 sampling use `sweep_paper.py --paper-resolution` then
`validate_paper.py --input data/mc_flat_full.npz`. This costs about 98 times the
default flatland photon count. The exit Fresnel assumption remains. A custom sweep
can use `--out` and validation can use `--report` to avoid replacing default results.

Run `validate_issa.py 12 --compare-pheo` with both datasets installed to regenerate
`reports/compare_pheo.md`. Only the pheomelanin law changes between paired fits.

For the view versus illumination comparison, compile
`cc -O2 -I../../lightrt/examples/mtlxrender tests/skin_direction.c -lm -o /tmp/skin_direction`
and run `/tmp/skin_direction`. This isolates skin in lbs_eval, removes the incident cosine,
and checks the two orientations against the shared layer weight and skin factor.
The historical angular_probe.md used homogeneous blood. Its original script writes
only the MC rows, so keep the historical interpretation separate.

## Current angular and spatial response

Run from this directory with the skin virtual environment installed. Keep the
photon archives in a work directory. Only the training archive enters the fit.
The boundary sampler comes from LightRT. The volume simulation is independent
of the analytic response. The model keeps the v3 optical calibration fixed.

```sh
work=$(mktemp -d)
rt=../../lightrt
export OPENBLAS_NUM_THREADS=1
cc -O3 -fopenmp -ffp-contract=off -I"$rt/examples/mtlxrender" mc/skin_study.c -lm -o "$work/study"
OMP_NUM_THREADS=12 .venv/bin/python -I scripts/measure_response.py "$work"
OMP_NUM_THREADS=12 .venv/bin/python -I scripts/measure_response.py "$work" --grazing
OMP_NUM_THREADS=12 .venv/bin/python -I scripts/measure_response.py "$work" --strip
.venv/bin/python -I scripts/fit_response.py "$work"
python3 -I scripts/gen_response.py "$rt"
cc -O2 -ffp-contract=off -I"$rt/examples/mtlxrender" tests/response_dump.c -lm -o "$work/response_dump"
.venv/bin/python -I scripts/validate_response.py "$work"
```

The fit writes `model/skin_response.json`. The angular pass refines the coefficients on
the training archive only against the anchored shape, including clipping, caps and exit
quadrature; `normal_gain` is computed from the NIST calibration C over the IOR 1.4 normal pass,
not fitted to the volume MC. Generation updates LightRT's `skin_profile.inc` and
`skin_profile.glsl`, including `LBS_SKIN_NORMAL_GAIN` (`normal_gain` in
`model/skin_response.json`). LightRT divides the profile product by its value at normal and
applies that gain, so the normal return is C rho whatever the profile;
`measure_response.py --fresh` writes the sweep that confirmed it. Rebuild the renderer and regenerate
the spectral Vulkan replay header after changing coefficients. See
`reports/validate_response.md` for the held-out comparison, including native
and resampled haemoglobin grids. To check the render with the rebuilt binary
in `$exe`, run the following commands.

```sh
.venv/bin/python -I scripts/render_presets.py "$rt/examples/mtlxrender" 1024 "$exe"
.venv/bin/python -I scripts/render_diffusion.py "$exe" 256
```
