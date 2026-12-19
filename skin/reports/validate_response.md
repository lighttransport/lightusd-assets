# Independent spectral response check

Train on 64 Sobol skin settings (seed 173). Test on 32 disjoint settings (seed 991),
four wavelengths per setting including 380 and 780 nm, 11 incident angles from 0 to 89°,
five roughnesses including the unseen 0.55. 7,040 held-out cases, 8,000 photons each.
The 3D HG volume walk uses v3 packaging. Rough air boundaries use the LightRT Smith GGX
walk with Fresnel refraction in both directions. Zero denotes a smooth Fresnel reference.
No Smith walk exhausted its bounce budget. This reference shares the boundary sampler
with LightRT, and uses a separate volume estimator from the closed form.

Fixed and Optical use the original guard. Narrow uses the optical profile with the guard fading from 8/512 to 9/512. Each cell is RMS absolute
reflectance error / RMS after matching each normal return to MC to isolate angular shape.
The kernel is integrated over exits including both caps (256 cosine midpoint samples),
IOR 1.4, specular weight one, no coat. Surface reflection excluded on both sides.
MC sampling noise is present in both errors.

| Cases | Fixed | Optical | Narrow |
|---|---|---|---|
| All | 0.11562 / 0.10627 | 0.07516 / 0.06079 | 0.04945 / 0.02572 |
| Roughness 0 | 0.04380 / 0.03474 | 0.04392 / 0.03380 | 0.04392 / 0.03380 |
| Roughness 0.2 | 0.05764 / 0.04877 | 0.05428 / 0.04340 | 0.05428 / 0.04340 |
| Roughness 0.4 | 0.11931 / 0.11029 | 0.07349 / 0.06086 | 0.03934 / 0.00779 |
| Roughness 0.55 | 0.14713 / 0.13657 | 0.09120 / 0.07402 | 0.05237 / 0.01225 |
| Roughness 0.7 | 0.16037 / 0.14854 | 0.09825 / 0.07916 | 0.05534 / 0.00849 |
| 0° | 0.03606 / 0.00000 | 0.04187 / 0.00000 | 0.04184 / 0.00000 |
| 15° | 0.03679 / 0.00455 | 0.04270 / 0.00453 | 0.04268 / 0.00453 |
| 30° | 0.03843 / 0.00624 | 0.04431 / 0.00541 | 0.04429 / 0.00541 |
| 50° | 0.04058 / 0.01230 | 0.04474 / 0.00624 | 0.04472 / 0.00624 |
| 65° | 0.04430 / 0.02063 | 0.04369 / 0.00743 | 0.04367 / 0.00743 |
| 70° | 0.05052 / 0.02805 | 0.04319 / 0.00803 | 0.04317 / 0.00803 |
| 75° | 0.06575 / 0.04459 | 0.04323 / 0.00897 | 0.04321 / 0.00897 |
| 82° | 0.11649 / 0.10040 | 0.04334 / 0.01230 | 0.04332 / 0.01230 |
| 85° | 0.15816 / 0.14628 | 0.05265 / 0.03056 | 0.05264 / 0.03056 |
| 87° | 0.19570 / 0.18797 | 0.06669 / 0.05248 | 0.06668 / 0.05248 |
| 89° | 0.23570 / 0.23237 | 0.19965 / 0.19110 | 0.06809 / 0.05613 |

## Bidirectional bins

Preset III, 550 nm. Draw incidence cosine-weighted within each of eight equal cosine bins,
150,000 photons per bin. Divide exit weight by bin projected solid angle to recover
the azimuth-averaged BRDF. Report RMS asymmetry relative to RMS magnitude.
The model uses 32 midpoint samples on each axis within each bin.

| Roughness | MC asymmetry | Model asymmetry | BRDF RMS error (sr⁻¹) |
|---|---:|---:|---:|
| 0 | 0.0253 | 1.9e-16 | 0.00335 |
| 0.2 | 0.0225 | 1.9e-16 | 0.00348 |
| 0.4 | 0.0230 | 1.9e-16 | 0.00481 |
| 0.7 | 0.0255 | 1.9e-16 | 0.00710 |

## Dark blue repeat

Preset V at 450 nm, smooth boundary. Four seeds with 500,000 packets per direction.
Normal return 0.007474. Ratios of mean return at 70° and 85° to normal
are 1.1838 and 0.5922.
This weak signal has higher relative noise than most wavelengths.

## Spatial diffusion

Normal incidence, MC return above 0.004. Median and 90th percentile absolute relative
mean-radius error. CDF error is mean absolute error over 14 log-spaced radii from
0.0025 to 20.48 mm. Returned-weight mean weights each case by its MC albedo.

| Profile | Median | p90 | CDF error | Returned-weight mean CDF error |
|---|---:|---:|---:|---:|
| Previous | 0.1019 | 0.3135 | 0.0432 | 0.0394 |
| Radius only | 0.0365 | 0.2198 | 0.0413 | 0.0339 |
| Radius and exponential distance | 0.0365 | 0.2198 | 0.0183 | 0.0123 |

640 spatial cases above threshold out of 640 normal cases.

## Kernel validation

Across all 7040 cases, using the production 5 nm Hb grid, the host integral differs from Python by at most 4.22e-07.
Reversing both directions changes the integral by at most 4.75e-08.
Maximum relative radius difference 7.31e-07.
Against the native Hb grid the corresponding maxima are 0.00478 and 0.01580.
Compiled reflectance RMS against MC is 0.04951.

## Fresh grazing sweep

The original comparison informed the guard choice. This separate sweep uses
eight new Sobol settings (seed 2831), four wavelengths and roughnesses
0.2, 0.4, 0.55 and 0.7. Each of 896 cases uses 5,000 photons.
Below cosine 1/64 both guards block the skin return. Entries are absolute RMS.

| Angle | Original guard | Narrow guard |
|---|---:|---:|
| 88.3° | 0.07531 | 0.07530 |
| 88.6° | 0.07758 | 0.07729 |
| 88.9° | 0.17678 | 0.07932 |
| 89° | 0.23856 | 0.08082 |
| 89.04° | 0.26514 | 0.08020 |
| 89.08° | 0.29618 | 0.18005 |
| 89.12° | 0.31847 | 0.31847 |
