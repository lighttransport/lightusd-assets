# usdrecord parity scenes

Small generated USD scenes that each isolate one usdrecord (UsdAppUtilsFrameRecorder over Storm) behaviour. LightUSD's `tools/render_compare/check_usdrecord_parity.py` renders them with usdrecord and with `lusdrender -usdrecordLook -autoframe`, then compares colour, depth, Neye and primId.

| Group | Scenes |
| --- | --- |
| Textures | `tex_diffuse_srgb`, `tex_diffuse_raw`, `tex_wrap_repeat_mirror`, `tex_scale_bias`, `tex_roughness_metallic`, `tex_normal_map`, `tex_emissive` |
| Opacity | `opacity_constant`, `opacity_texture_cutout`, `displayOpacity` |
| Primvars | `displayColor_vertex`, `displayColor_uniform_faceVarying` |
| Geometry | `implicit_prims`, `subdiv_catmullclark`, `xform_hierarchy_scale`, `native_instancing`, `point_instancer`, `geomsubset_materials`, `backface_single_double` |
| Cameras | `camera_ortho`, `camera_lens_shift` (both `main_cam`) |
| Lights | `light_sphere`, `light_rect`, `light_distant_strong`, `light_dome_texture_bound` |

`scenes/` is generated. After editing `generate.py`, regenerate it with `python3 generate.py`; the output is byte-stable and needs no third-party packages. Textures are tiny procedural PNGs.

Run the comparison from a LightUSD checkout:

```sh
LIGHTUSD_ASSETS_ROOT=/path/to/lightusd-assets \
python3 tools/render_compare/check_usdrecord_parity.py \
  --usdrecord-root /path/to/OpenUSD/install --lusdrender build/tools/lusdrender/lusdrender \
  --out /tmp/usdrecord-parity --limits tests/feat/usdrecord-parity/limits.json
```

The usdrecord build must support `--captureAov color|depth|Neye|primId`. Per-scene tolerances and known differences are in LightUSD's `tests/feat/usdrecord-parity/limits.json`. `displayOpacity` is a known difference: Storm alpha-blends data AOVs for translucent fallback-material prims.
