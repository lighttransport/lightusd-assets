# Independent spectral response check

Train on 64 Sobol skin settings (seed 173). Test on 32 disjoint settings (seed 991),
four wavelengths per setting including 380 and 780 nm, 11 incident angles from 0 to 89°,
five roughnesses including the unseen 0.55. 7,040 held-out cases, 8,000 photons each.
The 3D HG volume walk uses v3 packaging. Rough air boundaries use the LightRT Smith GGX
walk with Fresnel refraction in both directions. Zero denotes a smooth Fresnel reference.
No Smith walk exhausted its bounce budget. This reference shares the boundary sampler
with LightRT, and uses a separate volume estimator from the closed form.

Fixed and Optical use the original guard. Narrow uses the optical profile with the guard fading from 8/512 to 9/512. Strip adds the certified grazing pass, including the smooth-coat extension above 1/32 (α < 5/64, μ ≤ 11/128).
Anchored (shipped) divides the profile by its value at normal and applies the NIST normal gain
1.083004 (calibration C over the IOR 1.4 normal pass): no constant is fitted to this MC. Each cell is RMS absolute
reflectance error / RMS after matching each normal return to MC to isolate angular shape.
The kernel is integrated over exits including both caps (256 cosine midpoint samples),
IOR 1.4, specular weight one, no coat. Surface reflection excluded on both sides.
MC sampling noise is present in both errors.

| Cases | Fixed | Optical | Narrow | Strip | Anchored |
|---|---|---|---|---|---|
| All | 0.11562 / 0.10627 | 0.07516 / 0.06079 | 0.04945 / 0.02572 | 0.04664 / 0.01978 | 0.03352 / 0.02083 |
| Roughness 0 | 0.04380 / 0.03474 | 0.04392 / 0.03380 | 0.04392 / 0.03380 | 0.03774 / 0.02507 | 0.03402 / 0.02633 |
| Roughness 0.2 | 0.05764 / 0.04877 | 0.05428 / 0.04340 | 0.05428 / 0.04340 | 0.04602 / 0.03232 | 0.04192 / 0.03455 |
| Roughness 0.4 | 0.11931 / 0.11029 | 0.07349 / 0.06086 | 0.03934 / 0.00779 | 0.03930 / 0.00779 | 0.02618 / 0.00779 |
| Roughness 0.55 | 0.14713 / 0.13657 | 0.09120 / 0.07402 | 0.05237 / 0.01225 | 0.05231 / 0.01225 | 0.03244 / 0.01225 |
| Roughness 0.7 | 0.16037 / 0.14854 | 0.09825 / 0.07916 | 0.05534 / 0.00849 | 0.05528 / 0.00849 | 0.03108 / 0.00849 |
| 0° | 0.03606 / 0.00000 | 0.04187 / 0.00000 | 0.04184 / 0.00000 | 0.04178 / 0.00000 | 0.02543 / 0.00000 |
| 15° | 0.03679 / 0.00455 | 0.04270 / 0.00453 | 0.04268 / 0.00453 | 0.04262 / 0.00453 | 0.02594 / 0.00453 |
| 30° | 0.03843 / 0.00624 | 0.04431 / 0.00541 | 0.04429 / 0.00541 | 0.04423 / 0.00541 | 0.02691 / 0.00541 |
| 50° | 0.04058 / 0.01230 | 0.04474 / 0.00624 | 0.04472 / 0.00624 | 0.04466 / 0.00624 | 0.02774 / 0.00624 |
| 65° | 0.04430 / 0.02063 | 0.04369 / 0.00743 | 0.04367 / 0.00743 | 0.04361 / 0.00743 | 0.02838 / 0.00743 |
| 70° | 0.05052 / 0.02805 | 0.04319 / 0.00803 | 0.04317 / 0.00803 | 0.04311 / 0.00803 | 0.02817 / 0.00803 |
| 75° | 0.06575 / 0.04459 | 0.04323 / 0.00897 | 0.04321 / 0.00897 | 0.04315 / 0.00897 | 0.02836 / 0.00897 |
| 82° | 0.11649 / 0.10040 | 0.04334 / 0.01230 | 0.04332 / 0.01230 | 0.04326 / 0.01229 | 0.03027 / 0.01413 |
| 85° | 0.15816 / 0.14628 | 0.05265 / 0.03056 | 0.05264 / 0.03056 | 0.05258 / 0.03054 | 0.04278 / 0.03298 |
| 87° | 0.19570 / 0.18797 | 0.06669 / 0.05248 | 0.06668 / 0.05248 | 0.06050 / 0.04413 | 0.05238 / 0.04593 |
| 89° | 0.23570 / 0.23237 | 0.19965 / 0.19110 | 0.06809 / 0.05613 | 0.04999 / 0.03135 | 0.04069 / 0.03297 |

## Bidirectional bins

Preset III, 550 nm. Draw incidence cosine-weighted within each of eight equal cosine bins,
150,000 photons per bin. Divide exit weight by bin projected solid angle to recover
the azimuth-averaged BRDF. Report RMS asymmetry relative to RMS magnitude.
The model uses 32 midpoint samples on each axis within each bin.

| Roughness | MC asymmetry | Model asymmetry | BRDF RMS error (sr⁻¹) |
|---|---:|---:|---:|
| 0 | 0.0253 | 2e-16 | 0.00321 |
| 0.2 | 0.0225 | 1.9e-16 | 0.00345 |
| 0.4 | 0.0230 | 1.9e-16 | 0.00473 |
| 0.7 | 0.0255 | 2.2e-16 | 0.00698 |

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

Across all 7040 cases, using the production 5 nm Hb grid, the host integral differs from Python by at most 3.73e-07.
Reversing both directions changes the integral by at most 4.73e-08.
Maximum relative radius difference 7.31e-07.
Against the native Hb grid the corresponding maxima are 0.00470 and 0.01580.
Compiled reflectance RMS against MC is 0.03354.

## Fresh confirmation of the normal anchoring

1792 cases (seed 4057, 16 settings, four wavelengths, 8,000 photons), generated after the
anchoring was chosen. RMS absolute reflectance error.

| Cases | Fixed | Strip | Anchored |
|---|---:|---:|---:|
| All | 0.11551 | 0.05146 | 0.03708 |
| 0° | 0.04040 | 0.04631 | 0.02880 |
| 20° | 0.04131 | 0.04742 | 0.02936 |
| 45° | 0.04446 | 0.04919 | 0.03099 |
| 60° | 0.04501 | 0.04764 | 0.03090 |
| 75° | 0.06934 | 0.04710 | 0.03118 |
| 85° | 0.16837 | 0.06007 | 0.04983 |
| 88° | 0.22998 | 0.06022 | 0.05060 |
| Roughness 0.1 | 0.06056 | 0.05047 | 0.04588 |
| Roughness 0.3 | 0.08831 | 0.04147 | 0.03172 |
| Roughness 0.5 | 0.13606 | 0.05288 | 0.03381 |
| Roughness 0.65 | 0.15293 | 0.05940 | 0.03527 |

## Fresh grazing sweep

Eight new Sobol settings (seed 2831), four wavelengths, roughness [0.2  0.4  0.55 0.7 ].
896 cases at 5,000 photons each. Maximum host discrepancy in either direction 2.9e-07.
Entries are RMS absolute reflectance errors. Only the strip allows skin return below cosine 1/64.

| Cases | Original guard | Narrow guard | Strip | Anchored |
|---|---:|---:|---:|---:|
| 88.3° | 0.07531 | 0.07530 | 0.06477 | 0.05354 |
| 88.6° | 0.07758 | 0.07729 | 0.06377 | 0.05272 |
| 88.9° | 0.17678 | 0.07932 | 0.06283 | 0.05160 |
| 89° | 0.23856 | 0.08082 | 0.06328 | 0.05211 |
| 89.04° | 0.26514 | 0.08020 | 0.06238 | 0.05111 |
| 89.08° | 0.29618 | 0.18005 | 0.06862 | 0.06121 |
| 89.12° | 0.31847 | 0.31847 | 0.06892 | 0.06107 |
| Roughness 0.2 | 0.13764 | 0.13412 | 0.08298 | 0.08273 |
| Roughness 0.4 | 0.21546 | 0.13631 | 0.05142 | 0.04422 |
| Roughness 0.55 | 0.25561 | 0.16469 | 0.06223 | 0.04447 |
| Roughness 0.7 | 0.27314 | 0.17449 | 0.05910 | 0.03588 |

## Fresh strip sweep

Eight new Sobol settings (seed 8543), four wavelengths, roughness [0.   0.2  0.4  0.55 0.7 ].
960 cases at 5,000 photons each. Maximum host discrepancy in either direction 7.11e-07.
Entries are RMS absolute reflectance errors. Only the strip allows skin return below cosine 1/64.

| Cases | Original guard | Narrow guard | Strip | Anchored |
|---|---:|---:|---:|---:|
| 89.12° | 0.26370 | 0.26370 | 0.04916 | 0.04262 |
| 89.3° | 0.26326 | 0.26326 | 0.04890 | 0.04247 |
| 89.5° | 0.26228 | 0.26228 | 0.04825 | 0.04193 |
| 89.75° | 0.26087 | 0.26087 | 0.04771 | 0.04154 |
| 89.9° | 0.25954 | 0.25954 | 0.04700 | 0.04143 |
| 89.99° | 0.25841 | 0.25841 | 0.04609 | 0.04091 |
| Roughness 0 | 0.02036 | 0.02036 | 0.00275 | 0.00333 |
| Roughness 0.2 | 0.16205 | 0.16205 | 0.07016 | 0.07021 |
| Roughness 0.4 | 0.28719 | 0.28719 | 0.04800 | 0.04777 |
| Roughness 0.55 | 0.33055 | 0.33055 | 0.04739 | 0.02977 |
| Roughness 0.7 | 0.35086 | 0.35086 | 0.04442 | 0.02524 |
