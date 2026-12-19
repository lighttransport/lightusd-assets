# Skin presets rendered with mtlxrender --spectral

Sphere, subsurface lobe only (skin_weight 1), uniform dome, 1024 spp, mean over the centre disc of the linear EXR output. Expected: CIE integral of light x model albedo x the capped reciprocal angular response over the disc, scaled by the render of a grey (0.5) sphere under the same light. RGB path: lightbsdf_surface with the preset's D65 linear sRGB albedo under the white RGB dome, relit by the light's white (RGB product); dE00 against the spectral reference.

| preset | light | rendered (spectral) | expected | max abs diff | RGB-path dE00 vs spectral |
|---|---|---|---|---|---|
| I | D65 | [0.5163, 0.3233, 0.2441] | [0.5171, 0.3234, 0.2447] | 0.0008 | 0.00 |
| I | A | [0.9402, 0.2511, 0.0512] | [0.9416, 0.2511, 0.0513] | 0.0013 | 1.35 |
| I | F11 | [0.7262, 0.2816, 0.1121] | [0.7304, 0.2807, 0.1128] | 0.0043 | 1.97 |
| III | D65 | [0.2731, 0.1127, 0.0486] | [0.2735, 0.1127, 0.0487] | 0.0004 | 0.00 |
| III | A | [0.4768, 0.0859, 0.0039] | [0.4775, 0.0859, 0.004] | 0.0007 | 3.87 |
| III | F11 | [0.3575, 0.102, 0.0168] | [0.3596, 0.1017, 0.0169] | 0.0021 | 3.42 |
| V | D65 | [0.0639, 0.0357, 0.0299] | [0.064, 0.0358, 0.03] | 0.0001 | 0.00 |
| V | A | [0.1158, 0.0275, 0.0063] | [0.1161, 0.0275, 0.0064] | 0.0003 | 0.80 |
| V | F11 | [0.0862, 0.0313, 0.0141] | [0.0869, 0.0313, 0.0142] | 0.0006 | 0.86 |
