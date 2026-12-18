# Skin presets rendered with mtlxrender --spectral

Sphere, subsurface lobe only (skin_weight 1), uniform dome, 1024 spp, mean over the centre disc of the linear EXR output. Expected: CIE integral of light x model albedo, scaled by the render of a grey (0.5) sphere under the same light. RGB path: lightbsdf_surface with the preset's D65 linear sRGB albedo under the white RGB dome, relit by the light's white (RGB product); dE00 against the spectral reference.

| preset | light | rendered (spectral) | expected | max abs diff | RGB-path dE00 vs spectral |
|---|---|---|---|---|---|
| I | D65 | [0.4762, 0.2981, 0.225] | [0.4768, 0.2981, 0.2256] | 0.0006 | 0.00 |
| I | A | [0.8671, 0.2315, 0.0473] | [0.8681, 0.2314, 0.0473] | 0.0010 | 1.35 |
| I | F11 | [0.6697, 0.2596, 0.1034] | [0.6733, 0.2587, 0.104] | 0.0036 | 1.97 |
| III | D65 | [0.2519, 0.1039, 0.0448] | [0.2522, 0.1039, 0.0449] | 0.0003 | 0.00 |
| III | A | [0.4398, 0.0792, 0.0036] | [0.4403, 0.0792, 0.0037] | 0.0005 | 3.87 |
| III | F11 | [0.3297, 0.0941, 0.0155] | [0.3315, 0.0937, 0.0156] | 0.0017 | 3.42 |
| V | D65 | [0.0589, 0.0329, 0.0276] | [0.059, 0.033, 0.0277] | 0.0001 | 0.00 |
| V | A | [0.1068, 0.0254, 0.0058] | [0.107, 0.0254, 0.0059] | 0.0002 | 0.80 |
| V | F11 | [0.0795, 0.0289, 0.013] | [0.0801, 0.0289, 0.0131] | 0.0005 | 0.86 |
