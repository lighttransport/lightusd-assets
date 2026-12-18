# Skin presets rendered with mtlxrender --spectral

Sphere, subsurface lobe only (skin_weight 1), uniform dome, 1024 spp, mean over the centre disc of the linear EXR output. Expected: CIE integral of light x model albedo, scaled by the render of a grey (0.5) sphere under the same light. RGB path: lightbsdf_surface with the preset's D65 linear sRGB albedo under the white RGB dome, relit by the light's white (RGB product); dE00 against the spectral reference.

| preset | light | rendered (spectral) | expected | max abs diff | RGB-path dE00 vs spectral |
|---|---|---|---|---|---|
| I | D65 | [0.479, 0.3125, 0.2119] | [0.4794, 0.3124, 0.2126] | 0.0007 | 0.00 |
| I | A | [0.8771, 0.2421, 0.0437] | [0.878, 0.242, 0.0438] | 0.0009 | 1.52 |
| I | F11 | [0.6774, 0.2706, 0.0912] | [0.6809, 0.2696, 0.0917] | 0.0035 | 2.60 |
| III | D65 | [0.2544, 0.1085, 0.0419] | [0.2547, 0.1085, 0.042] | 0.0002 | 0.00 |
| III | A | [0.4447, 0.0829, 0.0027] | [0.4452, 0.0829, 0.0027] | 0.0005 | 3.98 |
| III | F11 | [0.334, 0.0978, 0.0127] | [0.3357, 0.0974, 0.0128] | 0.0017 | 3.77 |
| V | D65 | [0.0591, 0.0345, 0.0255] | [0.0591, 0.0345, 0.0256] | 0.0001 | 0.00 |
| V | A | [0.1078, 0.0265, 0.0053] | [0.108, 0.0265, 0.0053] | 0.0002 | 0.97 |
| V | F11 | [0.0802, 0.0301, 0.0112] | [0.0807, 0.0301, 0.0113] | 0.0005 | 1.41 |
