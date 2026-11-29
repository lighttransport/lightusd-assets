# Gaussian splat reference renders

These thirteen reproducible float16 NumPy archives contain 320×180 Blender
5.3 Cycles reference renders at 256 samples, together with the seed-to-seed
noise floors and other capture settings in `meta.json`. They exercise pure
splats, spherical-harmonic degrees, camera and object motion, and mixed
mesh/splat visibility and emission. The images were generated from synthetic
scenes by LightUSD's `tests/gsplat/blender_make_and_export.py` and
`tests/gsplat/blender_mixed_scene.py`; they are not USD-WG assets.

Set `LIGHTUSD_ASSETS_ROOT` to this repository or `LIGHTUSD_GSPLAT_REFS` to
this directory to use the full set with LightUSD's Gaussian reference tests.
The source USD for pure-splat cases is generated as needed with
`LIGHTUSD_BLENDER`, or can be supplied via `LIGHTUSD_GSPLAT_REFERENCE_SCENES`.
The two standalone LightUSD fixtures remain usable without this repository.

See `doc/gsplat-rendering-spec.md` in LightUSD for the test commands,
comparison tolerances and regeneration instructions.
