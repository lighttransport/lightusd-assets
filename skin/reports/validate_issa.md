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

Findings:

- The NIST-forearm calibration transfers: across 884 records from 12 body sites and 8 groups the median RMS
  (0.0135) is close to the NIST test half (0.0123). Nothing was refitted.
- Lighter skin fits worse (Caucasian 0.024, Middle Eastern (Iraqi) 0.031; African 0.006). This is the
  same direction as NIST, where blood features dominate light skin and the closed form's blood terms carry
  most of the error.
- The model is too bright at the long end, increasingly so above 700 nm (+0.013 at 700 nm, +0.065 at
  740 nm, mean over records). NIST shows +0.007 at 780 nm. The ISSA instruments' last band, or a
  dermal-scattering slope tuned on a single site, are the candidates; this run does not separate them.
- Ear lobe (0.032) and palm (0.027) are the weakest sites. Both are thick or highly vascular tissue
  outside the two-layer structure's calibration range.
- As with NIST, almost every fit (856 of 884) puts a parameter at a range limit (mostly epidermis
  thickness, which is not identifiable separately from melanin).
