# LightHairBSDF tress in LightRT mtlxrender --spectral

Ribbon tress from `scripts/make_tress.py` (2500 fibers, several fibers deep); fiber direction dP/du, offset h = 2v - 1. Path tracing with 64 bounces (multiple scattering between fibers).

Furnace (no pigment; medulla 0.35, voids 3; uniform grey dome, 256 spp): tress / dome = 0.9975, 0.9976, 0.9971 (R, G, B); it must not exceed 1.

Mean linear sRGB of the tress centre (sun and sky, 128 spp; white balance is the renderer's D65 output, so A and F11 show the light's colour too):

| preset | D65 | A | F11 |
|---|---|---|---|
| black | 0.007 / 0.009 / 0.011 | 0.013 / 0.007 / 0.003 | 0.010 / 0.008 / 0.006 |
| brown | 0.013 / 0.010 / 0.011 | 0.024 / 0.008 / 0.003 | 0.017 / 0.010 / 0.006 |
| auburn | 0.016 / 0.011 / 0.011 | 0.029 / 0.009 / 0.003 | 0.021 / 0.010 / 0.006 |
| blond | 0.104 / 0.077 / 0.047 | 0.185 / 0.062 / 0.008 | 0.137 / 0.072 / 0.022 |
| red | 0.017 / 0.011 / 0.011 | 0.031 / 0.009 / 0.003 | 0.022 / 0.010 / 0.006 |
| grey | 0.280 / 0.294 / 0.308 | 0.526 / 0.241 / 0.074 | 0.399 / 0.269 / 0.164 |
| dyed | 0.015 / 0.009 / 0.014 | 0.028 / 0.007 / 0.003 | 0.016 / 0.008 / 0.008 |

Comparison with the CAVE swatch models: with ribbons and with tubes (`make_tress.py --tubes`,
`mtlxrender --hair-tubes`) the rendered red / blond ratio at 650 nm is the same (0.16), so ribbon geometry is
not the cause of the gap to the Kubelka-Munk prediction (0.52). The Kubelka-Munk model's free constants are:
fitting the swatches through the rendered tress itself (`render_curve.py`, `validate_cave.md` swatch model 2)
reproduces them as well (median RMS 0.0095) with lower pigment concentrations. Tube furnace: 0.990 with 512
bounces (dense tubes trap light; 64 bounces truncate to 0.926).
