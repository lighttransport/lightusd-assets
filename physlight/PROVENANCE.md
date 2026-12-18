# Provenance

## Origin

These assets come from **PhysLight**, created at **Wētā Digital** (now **Wētā FX**):
<https://github.com/wetadigital/physlight>. The files here were taken from the LightTransport
fork <https://github.com/lighttransport/physlight> at commit
`9d076d1074aad7257c04c39581a4d21f97fd2527` (branch `main`), retrieved 2026-12-18. The camera files
name `wetadigital` as `document_creator` and the `lightsaber` measurement system as the source of
the data (`measurement_equipment`). The authorship and contributors are in `CONTRIBUTORS.md`.

## What is here

| Path | Content | Changed? |
|---|---|---|
| `LICENSE`, `CONTRIBUTORS.md` | Apache-2.0 text and contributor notice of the fork | verbatim |
| `src/` | spectral sources and the PhysLight `usd/` schema sources, with the fork's relative paths | verbatim; `src/SHA256SUMS` |
| `usd/*.usda` | the same spectra as USD, `float2[] wavelength:<kind>` samples with LightUSD's `unitForWavelength`, `spectralTolerance` and `spectralEncoding` metadata, provenance in `customData` | converted |
| `exr/*.exr` | the same spectra as spectral OpenEXR (one image of N x 1 pixels, one pixel per spectrum, 5 nm bands, ZIP) | converted |
| `ENCODING.md` | per set: how many spectra fit cosine-8, how many need an adaptive knot curve, errors | generated |
| `tools/` | `convert_physlight.py`, `physlight_encode.c` | ours |

Converted sets: 48 camera sensitivities (`data/camera`, R/G/B, 380-780 nm at 5 nm), 3 older camera
sensitivities (`docs/tex/figures_src/data/camera`, from the RIT camspec database), CIE 1931 and 1964
colour-matching functions, CIE 2006 LMS cone fundamentals, CIE illuminant tables for fluorescent
(27) and LED (9) lamps, and the 138 Roscolux gel transmittances. The CIE D-series component table
(`CIE_illum_Dxx_comp.csv`, negative values, basis functions) is kept in `src/` only. The `physAreaLight`
USD schema sources in `src/usd/` are not converted, and the IES files, PDF, figures and notebooks of the
fork are not included.

## Licences

- PhysLight code and data: Apache-2.0 (`LICENSE`; the camera JSON headers say the same).
- CIE tables (`CIE_*.csv`, with `_metadata.json`): **CC BY-SA 4.0**, published by the International
  Commission on Illumination (identifiers in each metadata file). Derived files (`usd/CIE_*.usda`,
  `exr/CIE_*.exr`) carry the same licence. The fork's `CONTRIBUTORS.md` notes that some of its plots and data are
  CC-BY-SA.
- Older camera data: from the RIT camspec database (<http://www.cis.rit.edu/jwgu/research/camspec/camspec_database.txt>);
  check its terms before redistribution beyond this repository.
- Roscolux gel data: reproduced as in the fork; its terms are not stated there.
- Column labels of the FL and LED tables (`FL1..FL12`, `FL3_1..FL3_15`, `LED_B1..`) are inferred from the
  column order of CIE 015:2018 and are not in the source files.

## Conversion

`python3 tools/convert_physlight.py <fork checkout> <physlight_encode binary> <out dir>`; the encoder is
`tools/physlight_encode.c`, built against LightRT's `examples/mtlxrender/spectrum_fit.c` and TinyEXR v3.

- Values are divided by the peak of the set (`normalizationScale` in the USD `customData` and
  `scale=` in the EXR `spectralUnits`); the original value is `stored * scale`. Camera sets are already
  peak-1. Negative CIE values are clamped to 0.
- Wavelength samples are kept as in the source; nothing is resampled in the USD or EXR files.
- Each spectrum is also encoded with the LightUSD forms (cosine-8, or an adaptive knot curve with
  linear / held / Hermite segments) under a maximum absolute error of 0.01 on the peak-normalised
  spectrum; the chosen form, knot count and error are recorded per spectrum in the USD `customData`
  and summarised in `ENCODING.md`. Every spectrum meets the budget.
- Round trip: the EXR bands are the source values (checked on a camera set; all EXR files load with
  `exr_spectral_load_from_file`; all USDA files load with `lusdcat`).
- The attribute names `wavelength:sensitivity` (cameras, colour-matching functions, cone fundamentals),
  `wavelength:emission` (illuminants) and `wavelength:reflectance` (gel transmittance) follow
  `doc/lte_spectral_api.md` in LightUSD; `wavelength:sensitivity` is new there.

Checksums of the generated EXR files are in `SHA256SUMS`.
