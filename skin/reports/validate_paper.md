# Cross-check against the optics of Aliaga, Hery, Xia (arXiv:2201.10695)

MC: 256 points, 20000 packets, melanin cubic 0.002-0.43, blood quartic 0.001-0.30, epidermis 10-250 um, oxygenation 0-1, paper scattering law and g(lambda), n 1.40/1.40. 25 of 256 points lie inside the shipped model's parameter ranges.

| case | all: RMS / mean / max | in range: RMS / mean / max |
|---|---|---|
| A. shipped constants, paper optics as inputs | 0.0287 / 0.0183 / 0.1893 | 0.0161 / 0.0123 / 0.0603 |
| B. shipped constants and shipped optics (the C code) | 0.0359 / 0.0258 / 0.1896 | 0.0320 / 0.0244 / 0.0837 |
| C. constants refitted on the paper-optics MC | 0.0286 / 0.0177 / 0.1896 | 0.0149 / 0.0112 / 0.0607 |

Constants (P R0 K1 K2 B RS): shipped 2.173, 0.543, 6.299, 0, 0.03013, 1.598; refitted 2.114, 0.5396, 6.461, 1.214e-10, 0.02441, 1.598

Mean MC reflectance per wavelength (paper MC): [0.079, 0.074, 0.069, 0.075, 0.104, 0.116, 0.12, 0.119, 0.111, 0.118, 0.121, 0.17, 0.201, 0.221, 0.238, 0.254, 0.27, 0.285, 0.297, 0.3, 0.314]
Mean shipped-pipeline prediction (B): [0.068, 0.06, 0.052, 0.067, 0.117, 0.136, 0.141, 0.139, 0.126, 0.135, 0.138, 0.198, 0.23, 0.247, 0.261, 0.273, 0.285, 0.295, 0.303, 0.305, 0.315]
