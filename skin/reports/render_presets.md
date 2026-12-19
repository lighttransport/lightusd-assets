# Skin presets rendered with mtlxrender --spectral

Sphere, subsurface lobe only (skin_weight 1), uniform dome, 1024 spp, mean over the centre disc of the linear EXR output. Expected: CIE integral of light x model albedo x the capped reciprocal angular response over the disc, scaled by the render of a grey (0.5) sphere under the same light. RGB path: lightbsdf_surface with the preset's D65 linear sRGB albedo under the white RGB dome, relit by the light's white (RGB product); dE00 against the spectral reference.

| preset | light | rendered (spectral) | expected | max abs diff | RGB-path dE00 vs spectral |
|---|---|---|---|---|---|
| I | D65 | [0.4874, 0.2971, 0.2245] | [0.4883, 0.2971, 0.2251] | 0.0008 | 0.00 |
| I | A | [0.8879, 0.2295, 0.0472] | [0.8892, 0.2295, 0.0473] | 0.0013 | 1.35 |
| I | F11 | [0.6865, 0.2572, 0.1025] | [0.6906, 0.2563, 0.1031] | 0.0041 | 1.97 |
| III | D65 | [0.2644, 0.1053, 0.0443] | [0.2648, 0.1053, 0.0444] | 0.0004 | 0.00 |
| III | A | [0.4616, 0.0797, 0.0032] | [0.4623, 0.0797, 0.0032] | 0.0007 | 3.87 |
| III | F11 | [0.3465, 0.0949, 0.0148] | [0.3485, 0.0946, 0.0149] | 0.0020 | 3.42 |
| V | D65 | [0.0599, 0.0318, 0.0267] | [0.06, 0.0319, 0.0268] | 0.0001 | 0.00 |
| V | A | [0.1085, 0.0243, 0.0056] | [0.1087, 0.0244, 0.0056] | 0.0003 | 0.80 |
| V | F11 | [0.0805, 0.0278, 0.0125] | [0.0811, 0.0278, 0.0126] | 0.0006 | 0.86 |
