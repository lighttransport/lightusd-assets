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
| Animation | `anim_xform_timesamples`, `anim_points_color_timesamples`, `anim_visibility_timesamples`, `anim_skel_bend` (UsdSkel, `main_cam`) |
| Curves / points | `curves_linear_widths`, `curves_cubic_bspline`, `points_widths` |
| MaterialX | `mtlx_standard_surface`, `mtlx_standard_surface_coat`, `mtlx_standard_surface_texture` |
| Shading graph | `tex_transform2d`, `primvar_reader_color`, `primvar_reader_nodegraph`, `preview_ior_specular_color` |
| Topology / transforms | `normals_facevarying_authored`, `orientation_lefthanded`, `negative_scale_mirror`, `mesh_holes`, `reset_xform_stack` |
| Composition | `composition_refs_variants` (class + references + variant selection) |
| More lights | `light_disk`, `light_cylinder`, `light_spot_shaping`, `light_rect_shaping` (ShapingAPI), `light_temperature_exposure` |
| Combinations | `combo_pbr_textured_lit`, `tex_normal_map_rect_light`, `opacity_texture_blend`, `opacity_cutout_normal_map`, `emissive_with_lights`, `roughness_sweep_key`, `multi_light_rig`, `dome_texture_latlong` (lat-long sky texture), `spot_cone_on_floor`, `tex_wrap_clamp_black` |

Animated scenes render at frame 12 (layer `customLayerData` `usdrecordParityFrame`); curve and point scenes ask for `--complexity medium` (`usdrecordParityComplexity`), since usdrecord's default draws them as 1-pixel lines and points.

`scenes/` is generated. After editing `generate.py`, regenerate it with `python3 generate.py`; the output is byte-stable and needs no third-party packages. Textures are tiny procedural PNGs.

Run the comparison from a LightUSD checkout:

```sh
LIGHTUSD_ASSETS_ROOT=/path/to/lightusd-assets \
python3 tools/render_compare/check_usdrecord_parity.py \
  --usdrecord-root /path/to/OpenUSD/install --lusdrender build/tools/lusdrender/lusdrender \
  --out /tmp/usdrecord-parity --limits tests/feat/usdrecord-parity/limits.json
```

The usdrecord build must support `--captureAov color|depth|Neye|primId`. Per-scene tolerances and known differences are in LightUSD's `tests/feat/usdrecord-parity/limits.json`. `displayOpacity` is a known difference: Storm alpha-blends data AOVs for translucent fallback-material prims.
