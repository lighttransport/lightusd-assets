# Pheomelanin sensitivity

Fixed calibration v3 and eumelanin share 0.9. Each law fits the same four local parameters independently.
NIST test at 380–780 nm every 5 nm (anchored kernel at roughness 0.3, as in validate_mc_flat.md). ISSA at 380–740 nm: sample of up to 12 records per (body site, group), seed 0, 884 records (anchored kernel at roughness 0.3).
The paper variant replaces only pheomelanin with 2.9e15 λ^-4.75. Lower RMS is better.

| Dataset | n | production median / p90 | paper median / p90 | paper wins |
|---|---:|---:|---:|---:|
| NIST | 50 | 0.012356 / 0.018692 | 0.012386 / 0.017934 | 27 |
| ISSA | 884 | 0.013463 / 0.034818 | 0.014490 / 0.036776 | 148 |
