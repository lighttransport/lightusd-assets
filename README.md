# LightUSD assets and comparisons

Initialize USD-WG assets with `git submodule update --init --recursive`. The upstream checkout lives at `usd-wg/assets`; additions live outside the submodule. `lightusd/` is reserved for LightUSD-owned assets.

The canonical comparison tools are in `tools/render_compare`. Set `LIGHTUSD_ROOT` to the LightUSD source checkout, `USD_ASSETS_ROOT` to `usd-wg/assets` when needed, and pass renderer and Blender paths explicitly. See `tools/render_compare/README.md` for capture options. Use `python3 tools/sync_compare.py /path/to/lightusd` to update the LightUSD copy, or add `--check` to detect drift.

Upstream assets retain their own licenses and attribution; consult each asset before distributing derivatives. Generated captures and Blender files belong outside this repository.

The [USD-WG license inventory](usd-wg/LICENSES.md) links the upstream terms, and the [Blender coverage report](usd-wg/blender-coverage.json) records import/setup results for this submodule revision. No-derivatives assets, unclear-permission assets, and McUsd are excluded from generated Blender setups. A successful import does not establish visual equivalence.

For a full-assets run, set `OPENUSD_RELEASE_ROOT` and `OPENUSD_DEV_ROOT` to the installed OpenUSD profiles and invoke `tools/render_compare/capture_full_assets.py`. To compare one arbitrary USD-WG scene, use Blender's `--background --python tools/render_compare/repro_usd_wg_cycles.py -- INPUT.usd OUTPUT.blend`. The generated `.blend` and its JSON notes are local outputs. Launch the viewer with `python3 tools/render_compare/serve_viewer.py --assets-root "$USD_ASSETS_ROOT" /path/to/captures`.

LightUSD-authored Gaussian splat references are in [lightusd/gsplat](lightusd/gsplat/README.md).

[`physlight/`](physlight/PROVENANCE.md) holds the spectral data of Wētā Digital's PhysLight (camera
sensitivities, CIE tables, Roscolux gels) as USD and spectral EXR in LightUSD's spectral encoding, with
the verbatim sources and provenance. Licences differ per file (Apache-2.0, CC BY-SA 4.0 for the CIE tables).
