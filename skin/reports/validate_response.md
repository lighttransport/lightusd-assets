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
1.083004 (calibration C over the IOR 1.4 normal pass): no constant is fitted to this MC.
The angular coefficients were refit on the training archive with this anchoring, profile clip and caps in the loop.
Each cell is RMS absolute reflectance error / RMS after matching each normal return to MC to isolate angular shape.
The kernel is integrated over exits including both caps (256 cosine midpoint samples),
IOR 1.4, specular weight one, no coat. Surface reflection excluded on both sides.
MC sampling noise is present in both errors.

| Cases | Fixed | Optical | Narrow | Strip | Anchored |
|---|---|---|---|---|---|
| All | 0.11562 / 0.10627 | 0.07515 / 0.06079 | 0.04944 / 0.02572 | 0.04662 / 0.01977 | 0.03354 / 0.02080 |
| Roughness 0 | 0.04380 / 0.03474 | 0.04391 / 0.03380 | 0.04391 / 0.03380 | 0.03773 / 0.02507 | 0.03405 / 0.02631 |
| Roughness 0.2 | 0.05764 / 0.04877 | 0.05422 / 0.04340 | 0.05422 / 0.04340 | 0.04593 / 0.03230 | 0.04197 / 0.03447 |
| Roughness 0.4 | 0.11931 / 0.11029 | 0.07349 / 0.06086 | 0.03934 / 0.00780 | 0.03930 / 0.00779 | 0.02618 / 0.00779 |
| Roughness 0.55 | 0.14713 / 0.13657 | 0.09120 / 0.07402 | 0.05237 / 0.01225 | 0.05231 / 0.01225 | 0.03244 / 0.01225 |
| Roughness 0.7 | 0.16037 / 0.14854 | 0.09825 / 0.07916 | 0.05534 / 0.00849 | 0.05528 / 0.00849 | 0.03108 / 0.00849 |
| 0° | 0.03606 / 0.00000 | 0.04184 / 0.00000 | 0.04182 / 0.00000 | 0.04175 / 0.00000 | 0.02546 / 0.00000 |
| 15° | 0.03679 / 0.00455 | 0.04268 / 0.00453 | 0.04266 / 0.00453 | 0.04259 / 0.00453 | 0.02597 / 0.00453 |
| 30° | 0.03843 / 0.00624 | 0.04433 / 0.00541 | 0.04430 / 0.00541 | 0.04424 / 0.00541 | 0.02697 / 0.00541 |
| 50° | 0.04058 / 0.01230 | 0.04492 / 0.00622 | 0.04490 / 0.00622 | 0.04483 / 0.00622 | 0.02791 / 0.00622 |
| 65° | 0.04430 / 0.02063 | 0.04383 / 0.00740 | 0.04381 / 0.00740 | 0.04375 / 0.00740 | 0.02850 / 0.00740 |
| 70° | 0.05052 / 0.02805 | 0.04318 / 0.00804 | 0.04316 / 0.00804 | 0.04310 / 0.00804 | 0.02819 / 0.00803 |
| 75° | 0.06575 / 0.04459 | 0.04296 / 0.00885 | 0.04294 / 0.00885 | 0.04288 / 0.00885 | 0.02816 / 0.00885 |
| 82° | 0.11649 / 0.10040 | 0.04316 / 0.01238 | 0.04314 / 0.01238 | 0.04309 / 0.01238 | 0.03026 / 0.01406 |
| 85° | 0.15816 / 0.14628 | 0.05263 / 0.03054 | 0.05262 / 0.03054 | 0.05256 / 0.03051 | 0.04280 / 0.03291 |
| 87° | 0.19570 / 0.18797 | 0.06669 / 0.05249 | 0.06668 / 0.05249 | 0.06050 / 0.04413 | 0.05239 / 0.04590 |
| 89° | 0.23570 / 0.23237 | 0.19965 / 0.19110 | 0.06810 / 0.05614 | 0.04997 / 0.03134 | 0.04068 / 0.03293 |

## Bidirectional bins

Preset III, 550 nm. Draw incidence cosine-weighted within each of eight equal cosine bins,
150,000 photons per bin. Divide exit weight by bin projected solid angle to recover
the azimuth-averaged BRDF. Report RMS asymmetry relative to RMS magnitude.
The model uses 32 midpoint samples on each axis within each bin.

| Roughness | MC asymmetry | Model asymmetry | BRDF RMS error (sr⁻¹) |
|---|---:|---:|---:|
| 0 | 0.0253 | 2.2e-16 | 0.00324 |
| 0.2 | 0.0225 | 1.7e-16 | 0.00356 |
| 0.4 | 0.0230 | 1.6e-16 | 0.00473 |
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

Across all 7040 cases, using the production 5 nm Hb grid, the host integral differs from Python by at most 3.8e-07.
Reversing both directions changes the integral by at most 4.52e-08.
Maximum relative radius difference 7.31e-07.
Against the native Hb grid the corresponding maxima are 0.00470 and 0.01580.
Compiled reflectance RMS against MC is 0.03356.

## Below the certified grazing floor

The strip certificates stop at cosine 1/16384 (a band 0.0035 degrees from the horizon).
The skin pass is zero inside it, so the layer budget stays valid without a further certificate.
The cosine-weighted hemisphere fraction of the band is (1/16384)^2 = 3.73e-09.
Hypothetically continuing the strip pass below the floor changes the anchored directional
reflectance on these 7040 cases by at most 2.32e-09 absolute (median 5e-10;
maximum relative 4.36e-09), below the held-out anchored MC RMS 0.03354 by seven orders of magnitude.
The view cosine is clamped at 1e-4 and the incident cosine is not; the resulting elastic swap gap
is confined to this band and has the same negligible integrated effect.

## Fresh confirmation of the normal anchoring

1792 cases (seed 4057, 16 settings, four wavelengths, 8,000 photons), generated after the
anchoring was chosen. RMS absolute reflectance error.

| Cases | Fixed | Strip | Anchored |
|---|---:|---:|---:|
| All | 0.11551 | 0.05138 | 0.03708 |
| 0° | 0.04040 | 0.04625 | 0.02883 |
| 20° | 0.04131 | 0.04737 | 0.02940 |
| 45° | 0.04446 | 0.04934 | 0.03120 |
| 60° | 0.04501 | 0.04789 | 0.03114 |
| 75° | 0.06934 | 0.04680 | 0.03099 |
| 85° | 0.16837 | 0.05983 | 0.04976 |
| 88° | 0.22998 | 0.05999 | 0.05052 |
| Roughness 0.1 | 0.06056 | 0.05048 | 0.04597 |
| Roughness 0.3 | 0.08831 | 0.04106 | 0.03163 |
| Roughness 0.5 | 0.13606 | 0.05288 | 0.03381 |
| Roughness 0.65 | 0.15293 | 0.05940 | 0.03527 |

## Fresh grazing sweep

Eight new Sobol settings (seed 2831), four wavelengths, roughness [0.2  0.4  0.55 0.7 ].
896 cases at 5,000 photons each. Maximum host discrepancy in either direction 2.78e-07.
Entries are RMS absolute reflectance errors. Only the strip allows skin return below cosine 1/64.

| Cases | Original guard | Narrow guard | Strip | Anchored |
|---|---:|---:|---:|---:|
| 88.3° | 0.07532 | 0.07531 | 0.06478 | 0.05355 |
| 88.6° | 0.07759 | 0.07731 | 0.06376 | 0.05272 |
| 88.9° | 0.17678 | 0.07933 | 0.06282 | 0.05160 |
| 89° | 0.23856 | 0.08083 | 0.06326 | 0.05211 |
| 89.04° | 0.26514 | 0.08021 | 0.06236 | 0.05111 |
| 89.08° | 0.29618 | 0.18006 | 0.06861 | 0.06121 |
| 89.12° | 0.31847 | 0.31847 | 0.06891 | 0.06107 |
| Roughness 0.2 | 0.13765 | 0.13414 | 0.08294 | 0.08273 |
| Roughness 0.4 | 0.21546 | 0.13632 | 0.05142 | 0.04423 |
| Roughness 0.55 | 0.25561 | 0.16470 | 0.06223 | 0.04447 |
| Roughness 0.7 | 0.27314 | 0.17449 | 0.05910 | 0.03588 |

## Fresh strip sweep

Eight new Sobol settings (seed 8543), four wavelengths, roughness [0.   0.2  0.4  0.55 0.7 ].
960 cases at 5,000 photons each. Maximum host discrepancy in either direction 7.23e-07.
Entries are RMS absolute reflectance errors. Only the strip allows skin return below cosine 1/64.

| Cases | Original guard | Narrow guard | Strip | Anchored |
|---|---:|---:|---:|---:|
| 89.12° | 0.26370 | 0.26370 | 0.04917 | 0.04267 |
| 89.3° | 0.26326 | 0.26326 | 0.04889 | 0.04250 |
| 89.5° | 0.26228 | 0.26228 | 0.04825 | 0.04197 |
| 89.75° | 0.26087 | 0.26087 | 0.04770 | 0.04158 |
| 89.9° | 0.25954 | 0.25954 | 0.04698 | 0.04146 |
| 89.99° | 0.25841 | 0.25841 | 0.04606 | 0.04093 |
| Roughness 0 | 0.02036 | 0.02036 | 0.00287 | 0.00346 |
| Roughness 0.2 | 0.16205 | 0.16205 | 0.07013 | 0.07031 |
| Roughness 0.4 | 0.28719 | 0.28719 | 0.04800 | 0.04777 |
| Roughness 0.55 | 0.33055 | 0.33055 | 0.04739 | 0.02977 |
| Roughness 0.7 | 0.35086 | 0.35086 | 0.04442 | 0.02524 |
