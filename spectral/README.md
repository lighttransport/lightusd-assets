# Spectral asset library (USD + spectral EXR)

Measured spectral data for spectral rendering, converted to LightUSD's spectral attributes
(`float2[] wavelength:*`, see LightUSD `doc/lte_spectral_api.md`) and spectral OpenEXR. Native wavelength samples are kept in the USD
files; the EXR files are a common-grid export (no extrapolation). See [CATALOG.md](CATALOG.md) for what is here and what is not,
[LICENSES.md](LICENSES.md) for the data licences and [reports/acquisition-summary.md](reports/acquisition-summary.md) for the run report.

| Directory | Content | Licence |
|---|---|---|
| `open/refractiveindex/` | n, k of 105 materials (metals, semiconductors, dielectrics, glasses, polymers) | CC0 |
| `open/hyperspectral-envmaps/` | 2 hyperspectral environment maps (indoor, outdoor), 768x384, 31 bands, lossy JPEG XL EXR, about 5 MB each | CC BY 4.0 |
| `noncommercial/jiang-camspec/` | 28 camera sensitivities (Jiang et al. 2013) | CC BY-NC-SA 4.0, **noncommercial** |
| `../physlight/` | PhysLight cameras, CIE tables, Roscolux gels (separate task) | Apache-2.0 / CC BY-SA 4.0 |

Size policy: no committed asset over 5 MB, repository target about 80 MB. Larger datasets (spectral BRDFs, environment maps, scanned
images) are converted on your machine with `scripts/convert_*.py`; nothing of them is committed. Data whose licence could not be
established are catalogued only.

## Commands (Python 3.11+, stdlib only; the C tools need a C11 compiler)

```sh
python3 scripts/fetch.py --list                  # sources, status, licence
python3 scripts/fetch.py --dry-run               # live sizes and blockers, writes nothing
python3 scripts/fetch.py refractiveindex jiang-camspec    # fetch into .cache/ (idempotent, SHA-256 recorded)
python3 scripts/fetch.py --check                 # verify cached files
LIGHTRT_ROOT=<lightrt> TINYEXR_ROOT=<tinyexr> scripts/build_encoder.sh   # EXR/knot encoder, stack2exr, exrcheck
python3 scripts/normalize.py all                 # cache -> open/ and noncommercial/ (USD + EXR)
python3 scripts/build_catalog.py                 # manifest, provenance, catalog, previews, report
python3 scripts/validate.py                      # sizes, grids, ranges, EXR load, manifest hashes
python3 -m unittest discover -s tests            # tests
python3 examples/python/integrate.py             # XYZ and camera RGB under two illuminants
python3 examples/export_scenes.py                # Mitsuba 3 / PBRT-v4 scene files (not rendered here)
```

Large datasets (after downloading them yourself and reading their terms):

```sh
# needs numpy+scipy+h5py: uv venv .cache/venv && uv pip install --python .cache/venv/bin/python numpy scipy h5py
.cache/venv/bin/python scripts/convert_hdri.py indoor_scene1.zip out/ --size 768x384 --ac-bits 10 --ac-bits-last 8 --jxl-mantissa 9   # Fourier layout + JPEG XL EXR
python3 scripts/convert_texture.py cave <scene_dir> out/      # CAVE per-band PNGs -> spectral EXR
python3 scripts/convert_brdf.py rgl material_spec.bsdf out/   # RGL BRDF slices via Mitsuba 3 (not run here)
```

Wavelengths are nm. Relative camera sensitivities are not absolute QE; n and k are not BSDFs; reflectance derived from n,k in the example is
labelled as derived. The attribute `wavelength:sensitivity` and the `wavelength:ior` / `wavelength:extinction` pair are LightUSD proposals, not
official USD schemas.

The environment-map EXR files use TinyEXR's `EXR_COMPRESSION_JXL` (plain-C JPEG XL codec, lossy through mantissa rounding and AC quantisation). Reading them needs a TinyEXR built with `EXR_ENABLE_JXL_DECODE` and the Fourier spectral loader; older vendored copies cannot read them.
