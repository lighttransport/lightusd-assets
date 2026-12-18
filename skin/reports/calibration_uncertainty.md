# Calibration uncertainty: six random 50/50 splits of the NIST subjects

Each split recalibrates kb and ad on its training half and scores the held-out half (scripts/calibrate_nist.py --seed N; seed 0 is the shipped calibration).

| seed | kb | ad [cm^-1] | test median RMS | test max RMS | red extrapolation median |
|---|---|---|---|---|---|
| 0 | 0.57 | 86 | 0.0250 | 0.0320 | 0.0240 |
| 1 | 0.47 | 79 | 0.0256 | 0.0333 | 0.0190 |
| 2 | 0.57 | 93 | 0.0257 | 0.0310 | 0.0192 |
| 3 | 0.36 | 62 | 0.0244 | 0.0335 | 0.0173 |
| 4 | 0.36 | 51 | 0.0248 | 0.0319 | 0.0234 |
| 5 | 0.61 | 96 | 0.0243 | 0.0328 | 0.0194 |

kb 0.49 +- 0.11, ad 78 +- 18 (mean +- sd over splits; correlation 0.97). Held-out median RMS 0.0243-0.0257. The two knobs are poorly identified on their own (they trade off: more background absorption is offset by more scattering), but the held-out error does not depend on which pair is chosen, so the calibration result (about 0.025) is stable. MC noise: the closed-form constants vary by at most 0.0015 in albedo over bootstrap resamples of the sweep (bootstrap_fit.md).
