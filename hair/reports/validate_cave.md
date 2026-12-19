# LightHairBSDF pigments against the CAVE multispectral hair image

Data: CAVE multispectral database, skin and hair, `hairs_ms` (Yasuma et al., IEEE TIP 2010), fetched by `scripts/fetch_cave.sh` and not committed. Calibrated per band through the ColorChecker neutral row (largest calibration residual 0.0145); 420-700 nm.

Swatch model (see script): global s = 0.998, c = 1.158, surface-reflection weight kappa = 0.998.

| swatch | eumelanin | pheomelanin | RMS | max abs | dE00 D65 | dE00 A | dE00 F11 | RGB pipeline dE00 A | RGB pipeline dE00 F11 |
|---|---|---|---|---|---|---|---|---|---|
| black | 0.16 | 13.06 | 0.0059 | 0.0141 | 4.13 | 4.52 | 4.92 | 4.62 | 4.64 |
| dark brown | 1.23 | 2.41 | 0.0112 | 0.0272 | 8.42 | 5.80 | 7.73 | 7.11 | 10.70 |
| blond | 0.00 | 0.70 | 0.0344 | 0.0919 | 3.06 | 3.06 | 3.51 | 4.05 | 5.98 |
| auburn | 0.78 | 0.03 | 0.0197 | 0.0503 | 3.12 | 3.17 | 3.33 | 3.47 | 5.06 |
| red-brown | 1.94 | 1.06 | 0.0033 | 0.0079 | 2.40 | 1.34 | 1.91 | 3.84 | 4.48 |
| dark | 4.16 | 0.00 | 0.0049 | 0.0096 | 5.00 | 3.15 | 3.84 | 3.53 | 5.02 |

Leave-one-out (global s, c fitted without the swatch, then its pigments alone): RMS black 0.0096, dark brown 0.0120, blond 0.0346, auburn 0.0197, red-brown 0.0035, dark 0.0063.

Measured and fitted reflectance at 450 / 550 / 650 nm:

| swatch | measured | fitted |
|---|---|---|
| black | 0.018 / 0.025 / 0.038 | 0.033 / 0.033 / 0.037 |
| dark brown | 0.034 / 0.053 / 0.089 | 0.033 / 0.046 / 0.103 |
| blond | 0.160 / 0.301 / 0.449 | 0.140 / 0.313 / 0.466 |
| auburn | 0.096 / 0.173 / 0.281 | 0.085 / 0.184 / 0.290 |
| red-brown | 0.025 / 0.044 / 0.097 | 0.033 / 0.047 / 0.098 |
| dark | 0.031 / 0.038 / 0.051 | 0.033 / 0.034 / 0.050 |

Findings:

- The pigments reproduce the measured shapes of the light swatches (blond, auburn, red-brown: CIEDE2000 1.3-3.5 under D65, A and F11). The dark swatches are limited by the swatch model's floor: about 0.033 where black hair measures 0.018 at 450 nm. The floor is the fiber's surface reflection seen through the Kubelka-Munk mapping; it is a limit of this swatch model, not a measured property of the fibers.
- Eumelanin and pheomelanin are not separately identifiable from 420-700 nm reflectance: their spectra (exponents -3.33 and -4.70) are nearly proportional there. The split moves between swatches (black fits with pheomelanin 13), while the total absorption is stable. As with skin thickness and melanin, only the combination is measured.
- Under A and F11 the spectral model is closer to the measurement than an RGB pipeline that keeps the D65 colour, for 5 of 6 swatches (equal for black): the per-wavelength absorption carries the metamerism that an RGB albedo cannot.
- The image is lit non-uniformly: the white patch varies by about 25% top to bottom and is clipped. The swatches are calibrated through the patch row above them, so absolute levels are uncertain by about that much; the global scale s absorbs part of it.

## Swatch model 2: the path-traced tress

R(nm) = s R_tress(sigma_a(nm)), with R_tress from `render_curve.py` (mtlxrender --spectral, tubes, 256 bounces, uniform dome) and one global scale s = 1.594. This is the renderer's own multiple scattering, so these pigments are the ones that reproduce the swatches in a LightRT render of that tress.

| swatch | eumelanin | pheomelanin | sigma_a at 650 nm | RMS | dE00 D65 | dE00 A | dE00 F11 |
|---|---|---|---|---|---|---|---|
| black | 1.883 | 0.202 | 0.789 | 0.0030 | 3.11 | 1.36 | 2.13 |
| dark brown | 0.720 | 0.065 | 0.300 | 0.0119 | 5.30 | 4.46 | 5.16 |
| blond | 0.160 | 0.000 | 0.064 | 0.0226 | 3.13 | 2.54 | 3.56 |
| auburn | 0.275 | 0.001 | 0.110 | 0.0152 | 3.03 | 2.98 | 3.24 |
| red-brown | 0.487 | 0.655 | 0.314 | 0.0030 | 0.44 | 0.76 | 1.03 |
| dark | 1.368 | 0.005 | 0.548 | 0.0071 | 5.63 | 4.77 | 4.38 |

Median RMS 0.0095 (Kubelka-Munk model: 0.0086). The rendered tress is deep (about 50 fiber diameters) and traps light, so it needs far less absorption than the Kubelka-Munk fit for the same reflectance: the pigment concentrations a swatch implies depend on the swatch's structure, which the image does not record. Swatch model 2 is the one consistent with the renderer; with it, rendered and measured swatches agree by construction of the fit, not by prediction. The scale s exceeds 1: the curve is for a uniform dome, while the image is lit by a directional lamp and calibrated through the patch row above the swatches, so s absorbs that difference in lighting and is not a coverage.

This also explains the earlier render check (render_tress.md): rendered pigmented tresses looked dark next to the Kubelka-Munk prediction because that model's free constants, not the renderer, set the relation between absorption and swatch reflectance.
