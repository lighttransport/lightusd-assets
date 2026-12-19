# Skin model v3 against the International Skin Spectra Archive (ISSA)

Data: Lu et al., Scientific Data 12, 487 (2025), doi:10.1038/s41597-025-04857-5; data doi:10.6084/m9.figshare.28228571 (fetched by `scripts/fetch_issa.sh`, not committed; no licence stated). Calibration unchanged (kb 0.36, ad 64.0, vessel diameter 15 um, from NIST forearms). Per record the four skin parameters are fitted on 380-740 nm (the record's range). Sample: up to 12 records per (body site, group), seed 0. For reference, NIST forearm test subjects: median RMS 0.0123, p90 0.0186.

All: 884 records, RMS median 0.0135, p90 0.0348, max 0.1014; 856 at a parameter bound.

| body site | records | RMS median | p90 | max |
|---|---|---|---|---|
| Back of hand | 96 | 0.0087 | 0.0337 | 0.0484 |
| Outer arm | 96 | 0.0096 | 0.0315 | 0.0850 |
| Palm | 72 | 0.0273 | 0.0475 | 0.0866 |
| Ring finger | 33 | 0.0163 | 0.0252 | 0.0394 |
| Cheek | 96 | 0.0154 | 0.0280 | 0.0681 |
| Cheek bone | 33 | 0.0102 | 0.0186 | 0.0215 |
| Chin | 96 | 0.0139 | 0.0233 | 0.0376 |
| Ear lobe | 38 | 0.0315 | 0.0551 | 0.0821 |
| Forehead | 96 | 0.0140 | 0.0291 | 0.0424 |
| Inner arm | 96 | 0.0148 | 0.0446 | 0.1014 |
| Neck | 72 | 0.0070 | 0.0216 | 0.0357 |
| Nose tip | 60 | 0.0145 | 0.0269 | 0.0368 |

| group | records | RMS median | p90 | max |
|---|---|---|---|---|
| Middle Eastern (Arabian) | 108 | 0.0107 | 0.0167 | 0.0210 |
| African | 128 | 0.0056 | 0.0101 | 0.0171 |
| Caucasian | 120 | 0.0241 | 0.0429 | 0.0594 |
| Chinese | 120 | 0.0186 | 0.0340 | 0.0526 |
| Middle Eastern (Iraqi) | 108 | 0.0314 | 0.0480 | 0.1014 |
| Japanese | 108 | 0.0125 | 0.0223 | 0.0397 |
| South Asian (Pakistani) | 120 | 0.0116 | 0.0207 | 0.0443 |
| Southeast Asian (Thai) | 72 | 0.0111 | 0.0173 | 0.0264 |

Mean signed error by wavelength (model - measured): 380: -0.016, 420: -0.014, 460: -0.015, 500: -0.005, 540: -0.001, 580: +0.007, 620: -0.006, 660: +0.002, 700: +0.013, 740: +0.065.

Error at the long end by data origin (ISSA origin code; instrument; SCI/SCE; last wavelength):

| origin | records | instrument | spin | end nm | RMS median | err 700 | err 720 | err 740 |
|---|---|---|---|---|---|---|---|---|
| UK | 83 | ['SP'] | ['SCI'] | [700, 740] | 0.0285 | +0.029 | +0.047 | +0.067 |
| China2 | 27 | ['SP'] | ['SCI'] | [740] | 0.0089 | -0.003 | +0.003 | +0.014 |
| Middle East - Saudi Arabia | 108 | ['SP'] | ['SCI'] | [700] | 0.0107 | +0.003 | - | - |
| China | 84 | ['SP'] | ['SCI'] | [740] | 0.0227 | +0.021 | +0.035 | +0.051 |
| Middle East - Iraq | 108 | ['SP'] | ['SCI'] | [740] | 0.0314 | +0.027 | +0.058 | +0.093 |
| Southeast Asia - Thailand | 72 | ['SP'] | ['SCI'] | [700] | 0.0111 | +0.018 | - | - |
| Southern Asia - Pakistan | 105 | ['SP'] | ['SCI'] | [700] | 0.0115 | +0.017 | - | - |
| Spain | 6 | ['SP'] | ['SCI'] | [740] | 0.0133 | -0.004 | +0.003 | +0.014 |
| UK2 | 55 | ['SP'] | ['SCI'] | [700] | 0.0176 | +0.024 | - | - |
| UK3 | 128 | ['SP'] | ['SCI'] | [700, 740] | 0.0056 | -0.004 | -0.001 | -0.001 |
| Japan | 108 | ['SP'] | ['SCI'] | [700] | 0.0125 | +0.008 | - | - |

Findings:

- The NIST-forearm calibration transfers: across 884 records from 12 body sites and 8 groups the median RMS
  (0.0135) is close to the NIST test half (0.0123). Nothing was refitted.
- Lighter skin fits worse (Caucasian 0.024, Middle Eastern (Iraqi) 0.031; African 0.006). This is the same
  direction as NIST, where blood features dominate light skin and the closed form's blood terms carry most of
  the error.
- The bias above 700 nm (mean +0.065 at 740 nm) follows the measurement campaign, not the skin. The same
  group measured in two campaigns differs:
  - Chinese: "China" +0.051, "China2" +0.014 at 740 nm.
  - Caucasian: "UK" +0.067, "Spain" +0.014 (6 records).

  The campaigns with a small bias agree with NIST (+0.003 at 740 nm, +0.007 at 780 nm). So the model's own
  long-wavelength error is about +0.01, and the rest is a difference between ISSA campaigns (instrument
  calibration or sample preparation; ISSA records "spectrophotometer, specular included" for all of them).
  The model is not refitted to it.
- Ear lobe (0.032) and palm (0.027) are the weakest sites. Both are thick or highly vascular tissue outside
  the two-layer structure's calibration range.
- As with NIST, almost every fit (856 of 884) puts a parameter at a range limit (mostly epidermis thickness,
  which is not identifiable separately from melanin).
