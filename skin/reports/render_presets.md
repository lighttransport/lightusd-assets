# Skin presets rendered with mtlxrender --spectral

Sphere, subsurface lobe only (skin_weight 1), uniform dome, 1024 spp, mean over the centre disc of the linear EXR output. Expected: CIE integral of light x model albedo x the mean angular factor over the disc (1.0103), scaled by the render of a grey (0.5) sphere under the same light. RGB path: lightbsdf_surface with the preset's D65 linear sRGB albedo under the white RGB dome, relit by the light's white (RGB product); dE00 against the spectral reference.

| preset | light | rendered (spectral) | expected | max abs diff | RGB-path dE00 vs spectral |
|---|---|---|---|---|---|
| I | D65 | [0.4812, 0.3013, 0.2274] | [0.4817, 0.3012, 0.2279] | 0.0005 | 0.00 |
| I | A | [0.8763, 0.2339, 0.0478] | [0.877, 0.2338, 0.0478] | 0.0008 | 1.35 |
| I | F11 | [0.6768, 0.2624, 0.1045] | [0.6802, 0.2614, 0.105] | 0.0035 | 1.97 |
| III | D65 | [0.2546, 0.105, 0.0453] | [0.2548, 0.105, 0.0453] | 0.0002 | 0.00 |
| III | A | [0.4444, 0.0801, 0.0037] | [0.4448, 0.08, 0.0037] | 0.0004 | 3.87 |
| III | F11 | [0.3332, 0.0951, 0.0156] | [0.3349, 0.0947, 0.0157] | 0.0017 | 3.42 |
| V | D65 | [0.0595, 0.0333, 0.0279] | [0.0596, 0.0333, 0.028] | 0.0001 | 0.00 |
| V | A | [0.108, 0.0256, 0.0059] | [0.1081, 0.0256, 0.0059] | 0.0002 | 0.80 |
| V | F11 | [0.0804, 0.0292, 0.0132] | [0.0809, 0.0291, 0.0132] | 0.0005 | 0.86 |
