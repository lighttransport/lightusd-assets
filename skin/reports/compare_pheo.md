# Pheomelanin sensitivity

Fixed calibration v3 and eumelanin share 0.9. Each law fits the same four local parameters independently.
NIST test at 380–780 nm every 5 nm. ISSA at 380–740 nm, up to 12 records per cell, seed 0.
The paper variant replaces only pheomelanin with 2.9e15 λ^-4.75. Lower RMS is better.

| Dataset | n | production median / p90 | paper median / p90 | paper wins |
|---|---:|---:|---:|---:|
| NIST | 50 | 0.012330 / 0.018600 | 0.012343 / 0.017831 | 27 |
| ISSA | 884 | 0.013463 / 0.034821 | 0.014490 / 0.036781 | 148 |
