# Normal-return discrepancy: calibration MC against the volume MC

`scripts/normal_probe.py` runs `mc/skin_mc` on smooth normal-incidence training cases
(32 rows, 20,000 photons each), comparing it with the calibration sweep (`data/mc_calib.npz`)
and the response archives (`train.npz`, `test.npz`). `rho` is the closed-form albedo evaluated
with the v3 optics; `C` is the calibration normal-over-Lambertian ratio.

## Calibration sweep

`mc_calib.npz`: median Rn/Rl = 1.0350, return-weighted Rn/Rl = 1.0340; stored C = 1.0350.
This is the C used by the NIST anchoring. The calibration and volume MC use the same binomial
Fresnel boundary, HG g = 0.8 in both layers and indices 1.40 / 1.38; `skin_mc` reproduces the
stored `mc_calib.npz` rows exactly.

## Smooth normal-incidence sample

Medians / return-weighted ratios. `homogeneous` sets the vessel diameter to zero at the same
kb and ad; `packaged` uses v3 (15 um). `dermis IOR 1.40` is the ratio of that run to the
current 1.38 run on the same rows (medians).

| variant | ratios (median / weighted) |
|---|---|
| packaged (v3), Rn/Rl | 1.0364 / 1.0380 |
| packaged (v3), Rl/rho | 1.0157 / 1.0267 |
| packaged (v3), Rn/rho | 1.0593 / 1.0657 |
| homogeneous, Rn/Rl | 1.0322 / 1.0373 |
| homogeneous, Rl/rho | 1.0088 / 1.0087 |
| homogeneous, Rn/rho | 1.0601 / 1.0463 |
| dermis IOR 1.40 / 1.38, Rn | 0.9914 |
| dermis IOR 1.40 / 1.38, Rl | 0.9952 |

## Volume MC normal return relative to rho

`normal/rho` median / return-weighted by roughness; last column is the paired median normal
return at each roughness divided by the same case at roughness zero.

| sweep | normal/rho by roughness | paired vs smooth |
|---|---|---|
| train | 0: 1.0558 / 1.0566; 0.2: 1.0561 / 1.0587; 0.4: 1.0699 / 1.0690; 0.7: 1.0825 / 1.0872 | 0.2: 1.0018, 0.4: 1.0134, 0.7: 1.0310 |
| test | 0: 1.0609 / 1.0545; 0.2: 1.0606 / 1.0569; 0.4: 1.0681 / 1.0656; 0.55: 1.0774 / 1.0751; 0.7: 1.0904 / 1.0860 | 0.2: 1.0029, 0.4: 1.0108, 0.55: 1.0205, 0.7: 1.0290 |

## Resolution

1. The two MCs are not separate estimators of different physics: on a smooth boundary `skin_mc`
   and `skin_study`/`skin_mcn` agree, both use HG g = 0.8 and indices 1.40 / 1.38, and the
   packaged smooth Rn/Rl is about 1.036, consistent with C = 1.035. C is not the error.
2. The smooth normal return above C rho is mostly the closed-form fit residual: rho was fitted
   to homogeneous Lambertian returns, and packaged blood at 15 um changes the absorption fed to
   it, so packaged Rl/rho is about 1.02-1.03 (homogeneous: about 1.01). This is a
   property of the rational fit along the packaged distribution, not a physics disagreement.
3. The volume MC also raises the normal return with boundary roughness (about +0.2% at 0.2,
   +1.3% at 0.4 and +3.1% at 0.7 on paired cases). The shipped normal pass is constant in
   roughness by design.
4. Changing the dermis index to 1.40 lowers the normal return by about 1%, not raises it;
   the 1.4/1.38 choice in both MCs is therefore not the source of the 6-10% difference.
5. Consequently the volume-MC normal gain is not fitted: it would absorb the closed-form
   residual and the roughness coupling into the NIST anchoring. v3 and C = 1.035 stay fixed;
   the remaining normal error is reported, not calibrated away.

