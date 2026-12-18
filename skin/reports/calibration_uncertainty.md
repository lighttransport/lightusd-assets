# Calibration uncertainty: six random 50/50 splits of the NIST subjects (calibration v3, vessel diameter 15 um)

Each split recalibrates kb and ad on its training half and scores the held-out half (scripts/calibrate_nist.py --seed N --vd 15 --ad-max 200; seed 0 is the shipped calibration).

| seed | kb | ad [cm^-1] | test median RMS | test max RMS | red extrapolation median |
|---|---|---|---|---|---|
| 0 | 0.36 | 64 | 0.0123 | 0.0232 | 0.0157 |
| 1 | 0.36 | 74 | 0.0121 | 0.0252 | 0.0147 |
| 2 | 0.36 | 71 | 0.0118 | 0.0228 | 0.0162 |
| 3 | 0.15 | 30 | 0.0115 | 0.0247 | 0.0146 |
| 4 | 0.57 | 95 | 0.0117 | 0.0244 | 0.0156 |
| 5 | 0.15 | 30 | 0.0119 | 0.0263 | 0.0142 |

kb 0.33 +- 0.16, ad 61 +- 26 (mean +- sd over splits; correlation 0.98). Held-out median RMS 0.0115-0.0123. kb and ad trade against each other along a ridge (more background absorption offset by more scattering; two splits end on the lower edge of the search, 0.15 / 30), so they are not separately identified, but the held-out error hardly depends on which pair is chosen. Calibration v2 (homogeneous blood) gave 0.0243-0.0257 over the same six splits. MC noise: refitting the closed form on bootstrap resamples of the sweep moves preset albedos by at most 0.0015 (bootstrap_fit.md).
