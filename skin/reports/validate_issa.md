# Skin model v3 against the International Skin Spectra Archive (ISSA)

Data: Lu et al., Scientific Data 12, 487 (2025), doi:10.1038/s41597-025-04857-5; data doi:10.6084/m9.figshare.28228571 (fetched by `scripts/fetch_issa.sh`, not committed; no licence stated). Calibration unchanged (kb 0.36, ad 64.0, vessel diameter 15 um, from NIST forearms). Per record the four skin parameters are fitted on 380-740 nm (the record's range). Full archive (15256 workbook rows, 2107 origin-subject entries; 15256 pass the wavelength/mean filters). For reference, NIST forearm test subjects: median RMS 0.0123, p90 0.0186.

The comparison uses the shipped normal-anchored skin kernel at incidence cosine 1, specular weight 1, IOR 1.4 and specular roughness 0.3 (the material default), with the front-surface F0 added. Without the reciprocal exit cap this is exactly the closed form F0 + C*rho; the cap changes the fitted prediction by at most 0.001 absolute over all records (median of per-record maxima 5.52e-06); the RMS of the closed form at the anchored-fitted parameters differs by at most 0.000307.

All: 15256 records, RMS median 0.0139, p90 0.0311, max 0.1014; 14923 at a parameter bound.

| body site | records | RMS median | p90 | max | at bound | within NIST p90 | median ($f_m d$, um) | median blood | median O2 |
|---|---|---|---|---|---|---|---|---|---|
| Back of hand | 1716 | 0.0093 | 0.0282 | 0.0885 | 1668 (97%) | 75% | 4.6 | 0.0067 | 0.500 |
| Outer arm | 1632 | 0.0098 | 0.0306 | 0.0850 | 1541 (94%) | 75% | 4.7 | 0.0040 | 0.500 |
| Palm | 778 | 0.0322 | 0.0469 | 0.0912 | 774 (99%) | 35% | 3.1 | 0.0050 | 0.500 |
| Ring finger | 243 | 0.0191 | 0.0279 | 0.0394 | 243 (100%) | 44% | 2.6 | 0.0426 | 0.923 |
| Cheek | 2511 | 0.0157 | 0.0274 | 0.0745 | 2474 (99%) | 62% | 3.2 | 0.0088 | 0.505 |
| Cheek bone | 232 | 0.0116 | 0.0190 | 0.0327 | 229 (99%) | 87% | 3.9 | 0.0118 | 0.610 |
| Chin | 2072 | 0.0137 | 0.0231 | 0.0759 | 2044 (99%) | 77% | 3.1 | 0.0151 | 0.633 |
| Ear lobe | 480 | 0.0274 | 0.0410 | 0.0821 | 480 (100%) | 13% | 3.7 | 0.0049 | 0.730 |
| Forehead | 2092 | 0.0134 | 0.0253 | 0.0792 | 2036 (97%) | 72% | 3.9 | 0.0090 | 0.514 |
| Inner arm | 1692 | 0.0161 | 0.0375 | 0.1014 | 1680 (99%) | 57% | 3.4 | 0.0029 | 0.500 |
| Neck | 1162 | 0.0087 | 0.0213 | 0.0459 | 1115 (96%) | 86% | 3.5 | 0.0060 | 0.500 |
| Nose tip | 646 | 0.0163 | 0.0301 | 0.0625 | 639 (99%) | 61% | 3.4 | 0.0105 | 0.544 |

| group | records | RMS median | p90 | max |
|---|---|---|---|---|
| Middle Eastern (Arabian) | 963 | 0.0102 | 0.0174 | 0.0327 |
| African | 941 | 0.0053 | 0.0076 | 0.0264 |
| Caucasian | 2512 | 0.0220 | 0.0381 | 0.0687 |
| Chinese | 2935 | 0.0175 | 0.0326 | 0.0568 |
| Middle Eastern (Iraqi) | 1326 | 0.0290 | 0.0458 | 0.1014 |
| Japanese | 1062 | 0.0127 | 0.0221 | 0.0397 |
| South Asian (Pakistani) | 1405 | 0.0100 | 0.0196 | 0.0443 |
| Southeast Asian (Thai) | 4112 | 0.0105 | 0.0191 | 0.0532 |

Mean signed error by wavelength (model - measured): 380: -0.013, 420: -0.014, 460: -0.015, 500: -0.005, 540: +0.000, 580: +0.007, 620: -0.006, 660: +0.003, 700: +0.015, 740: +0.054.

Error at the long end by data origin (ISSA origin code; instrument; SCI/SCE; last wavelength):

| origin | records | instrument | spin | end nm | RMS median | err 700 | err 720 | err 740 |
|---|---|---|---|---|---|---|---|---|
| UK | 1501 | ['SP'] | ['SCI'] | [700, 740] | 0.0251 | +0.026 | +0.041 | +0.059 |
| China2 | 812 | ['SP'] | ['SCI'] | [740] | 0.0107 | -0.002 | +0.004 | +0.014 |
| Middle East - Saudi Arabia | 963 | ['SP'] | ['SCI'] | [700] | 0.0102 | +0.003 | - | - |
| China | 1805 | ['SP'] | ['SCI'] | [740] | 0.0220 | +0.020 | +0.033 | +0.050 |
| Middle East - Iraq | 1326 | ['SP'] | ['SCI'] | [740] | 0.0290 | +0.025 | +0.053 | +0.082 |
| Southeast Asia - Thailand | 4112 | ['SP'] | ['SCI'] | [700] | 0.0105 | +0.017 | - | - |
| Southern Asia - Pakistan | 1159 | ['SP'] | ['SCI'] | [700] | 0.0096 | +0.014 | - | - |
| Spain | 81 | ['SP'] | ['SCI'] | [740] | 0.0172 | +0.007 | +0.017 | +0.030 |
| UK2 | 1494 | ['SP'] | ['SCI'] | [700] | 0.0175 | +0.024 | - | - |
| UK3 | 941 | ['SP'] | ['SCI'] | [700, 740] | 0.0053 | -0.004 | +0.001 | +0.003 |
| Japan | 1062 | ['SP'] | ['SCI'] | [700] | 0.0127 | +0.008 | - | - |

Findings:

- The NIST-forearm calibration transfers without refitting: across 15256 records from 12 body sites and 8 groups the median RMS is 0.0139 (NIST test half 0.0123). 9 of 12 sites have median RMS below the NIST test p90 0.0186.
- Best sites: Neck (0.0087), Back of hand (0.0093). Weakest sites: Palm (0.0322), Ear lobe (0.0274).
- Groups: best African (0.0053), worst Middle Eastern (Iraqi) (0.0290); lighter skin fits worse, as on NIST, where blood features dominate light skin and the closed form's blood terms carry most of the error.
- Above 700 nm the model is too bright (mean +0.054 at 740 nm). That bias follows the measurement campaign rather than the skin:
  - Chinese: China +0.050, China2 +0.014 at 740 nm.
  - Caucasian: UK +0.059, Spain +0.030 at 740 nm.
  The low-bias campaigns agree with NIST (+0.003 at 740 nm, +0.007 at 780 nm). The model's own long-wavelength error is about +0.01; it is not refitted to the rest.
- Body-site support is uneven: all 12 sites are represented, from Cheek bone (232 records) and Ring finger (243) up to Cheek (2511); per-site record counts are in the table above.
- Body sites: all 12 sites can be fitted within the parameter bounds, including non-forearm and facial sites (9/12 with median RMS below 0.0186). Thick, glabrous or highly vascular sites are the stressed cases: Palm and Ear lobe are worst because they lie outside the two-layer epidermis/dermis structure (no stratum corneum thickness, cartilage or subcutaneous layer). No site-specific parameters are introduced; predictions elsewhere rely on the same four fitted parameters.
- As with NIST, most fits put a parameter at a range limit (14923 of 15256; most often epidermis thickness: 13827), mainly because epidermis thickness and melanin are not separately identifiable.

Anchored-kernel note: the material default roughness 0.3 gives the same normal-incidence return as the closed form except where the reciprocal exit cap binds (light skin, grazing exits); the refit reruns the validation with that cap in the loop.
