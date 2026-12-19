# Skin presets rendered with mtlxrender --spectral

Sphere, subsurface lobe only (skin_weight 1), uniform dome, 1024 spp, mean over the centre disc of the linear EXR output. Expected: CIE integral of light x model albedo x the capped reciprocal angular response over the disc, scaled by the render of a grey (0.5) sphere under the same light. RGB path: lightbsdf_surface with the preset's D65 linear sRGB albedo under the white RGB dome, relit by the light's white (RGB product); dE00 against the spectral reference.

| preset | light | rendered (spectral) | expected | max abs diff | RGB-path dE00 vs spectral |
|---|---|---|---|---|---|
| I | D65 | [0.494, 0.3093, 0.2335] | [0.4939, 0.3088, 0.2336] | 0.0005 | 0.00 |
| I | A | [0.8996, 0.2402, 0.049] | [0.8992, 0.2397, 0.049] | 0.0004 | 1.35 |
| I | F11 | [0.6947, 0.2694, 0.1072] | [0.6975, 0.268, 0.1077] | 0.0027 | 1.97 |
| III | D65 | [0.2613, 0.1078, 0.0465] | [0.2612, 0.1076, 0.0465] | 0.0001 | 0.00 |
| III | A | [0.4562, 0.0822, 0.0038] | [0.4561, 0.082, 0.0038] | 0.0002 | 3.87 |
| III | F11 | [0.342, 0.0976, 0.0161] | [0.3434, 0.0971, 0.0161] | 0.0013 | 3.42 |
| V | D65 | [0.0611, 0.0342, 0.0286] | [0.0611, 0.0341, 0.0287] | 0.0000 | 0.00 |
| V | A | [0.1108, 0.0263, 0.0061] | [0.1109, 0.0263, 0.0061] | 0.0001 | 0.80 |
| V | F11 | [0.0825, 0.03, 0.0135] | [0.0829, 0.0299, 0.0136] | 0.0004 | 0.86 |
