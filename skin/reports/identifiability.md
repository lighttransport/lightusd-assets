# Melanin versus epidermis thickness

Each preset moved along its melanin column (thickness x k, melanin / k, product fixed; thickness kept in 10-150 um, melanin in 0.002-0.40). Largest |delta albedo| over 380-780 nm and CIEDE2000 under D65 against the preset.

| preset | k | thickness um | melanin | max abs delta albedo | dE00 D65 |
|---|---|---|---|---|---|
| I | 0.5 | 20 | 0.0400 | 0.0045 | 0.24 |
| I | 0.75 | 30 | 0.0267 | 0.0022 | 0.12 |
| I | 1.5 | 60 | 0.0133 | 0.0044 | 0.24 |
| I | 2.0 | 80 | 0.0100 | 0.0086 | 0.47 |
| III | 0.5 | 30 | 0.2000 | 0.0020 | 0.17 |
| III | 0.75 | 45 | 0.1333 | 0.0010 | 0.09 |
| III | 1.5 | 90 | 0.0667 | 0.0020 | 0.17 |
| III | 2.0 | 120 | 0.0500 | 0.0040 | 0.34 |
| V | 0.75 | 68 | 0.3600 | 0.0003 | 0.02 |
| V | 1.5 | 135 | 0.1800 | 0.0006 | 0.04 |

Largest change 0.0086: below the model's 0.012 RMS error on measured skin (NIST held-out), so a measured spectrum or RGB cannot separate the two; only the melanin column (melanin x thickness, um) is recovered. `skin_from_rgb.py` writes it as `melanin_column_um`; its melanin and thickness maps individually follow the prior.
