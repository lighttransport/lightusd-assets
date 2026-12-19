# Direct MC fits to measured skin: arXiv:2201.10695 against the shipped model (8 NIST test subjects, 4000 packets)

Minor pigment extinction uses ln(10). Each model's own Monte Carlo (no closed form) is fitted per subject; RMS over 21 wavelengths, 380-780 nm.

| subject | arXiv:2201.10695 RMS | ours (v3) RMS | arXiv:2201.10695 err 420 | ours (v3) err 420 |
|---|---|---|---|---|
| 0 | 0.0284 | 0.0172 | +0.035 | +0.003 |
| 1 | 0.0558 | 0.0270 | +0.069 | -0.010 |
| 3 | 0.0426 | 0.0111 | -0.005 | -0.010 |
| 6 | 0.0364 | 0.0145 | -0.013 | -0.004 |
| 7 | 0.0209 | 0.0216 | -0.013 | +0.017 |
| 12 | 0.0352 | 0.0152 | +0.014 | +0.013 |
| 14 | 0.0414 | 0.0121 | +0.045 | -0.008 |
| 21 | 0.0598 | 0.0231 | +0.080 | +0.046 |

arXiv:2201.10695: per-subject RMS median 0.0389, max 0.0598; mean error (nm: err) 380: +0.078, 420: +0.027, 460: +0.028, 500: +0.018, 540: -0.017, 580: -0.030, 620: -0.043, 660: -0.040, 700: -0.044, 740: -0.019, 780: -0.007

ours (v3): per-subject RMS median 0.0162, max 0.0270; mean error (nm: err) 380: +0.011, 420: +0.006, 460: -0.004, 500: +0.008, 540: -0.013, 580: -0.015, 620: -0.005, 660: -0.003, 700: -0.008, 740: +0.007, 780: +0.013
