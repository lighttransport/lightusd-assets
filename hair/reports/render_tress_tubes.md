# LightHairBSDF tress in LightRT mtlxrender --spectral

Tube tress from `scripts/make_tress.py --tubes` (6-sided tubes; mtlxrender --hair-tubes: h from the radial normal, rays leave past the fiber's chord). Path tracing with 64 bounces (multiple scattering between fibers).

Furnace (no pigment; medulla 0.35, voids 3; uniform grey dome, 256 spp): tress / dome = 0.9286, 0.9281, 0.9288 (R, G, B); it must not exceed 1.

Mean linear sRGB of the tress centre (sun and sky, 128 spp; white balance is the renderer's D65 output, so A and F11 show the light's colour too):

| preset | D65 | A | F11 |
|---|---|---|---|
| black | 0.005 / 0.007 / 0.009 | 0.010 / 0.005 / 0.002 | 0.008 / 0.006 / 0.005 |
| brown | 0.010 / 0.008 / 0.009 | 0.018 / 0.007 / 0.002 | 0.013 / 0.007 / 0.005 |
| auburn | 0.012 / 0.008 / 0.009 | 0.022 / 0.007 / 0.002 | 0.016 / 0.008 / 0.005 |
| blond | 0.082 / 0.062 / 0.038 | 0.148 / 0.050 / 0.007 | 0.110 / 0.058 / 0.017 |
| red | 0.013 / 0.008 / 0.008 | 0.023 / 0.007 / 0.002 | 0.017 / 0.008 / 0.004 |
| grey | 0.231 / 0.240 / 0.251 | 0.434 / 0.197 / 0.060 | 0.329 / 0.221 / 0.134 |
| dyed | 0.011 / 0.007 / 0.011 | 0.021 / 0.005 / 0.003 | 0.012 / 0.006 / 0.006 |

Compared with the ribbon tress (render_tress.md), the presets keep their order and hue under all three
lights, and the spectral model's colour shifts between D65, A and F11 come from the light, not from the
geometry. Values are tress averages, not swatch reflectances: the CAVE swatch fit
(validate_cave.md, model 2) goes through the rendered curve of tress_curve.json instead.
