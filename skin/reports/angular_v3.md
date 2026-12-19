# Angular response with v3 vessel packaging

External directional incidence, all diffuse exits integrated. Each row uses the ratio of
mean returned weights at the given angle and normal incidence. Four runs of 100,000
photons per case, seeds 5/17/29/41, 12 threads. Blood 0.02, oxygenation 0.75,
eumelanin share 0.9, diameter 15 µm. The smooth MC boundary has no roughness control.

| Preset | nm | R(0) | R(70)/R(0) | R(85)/R(0) |
|---|---:|---:|---:|---:|
| I | 450 | 0.218420 | 0.94308 | 0.44987 |
| I | 550 | 0.263570 | 0.94984 | 0.45580 |
| I | 650 | 0.571164 | 0.88764 | 0.42085 |
| III | 450 | 0.059944 | 0.86219 | 0.40424 |
| III | 550 | 0.120197 | 0.87585 | 0.41212 |
| III | 650 | 0.306877 | 0.82989 | 0.38885 |
| V | 450 | 0.007445 | 1.19620 | 0.59464 |
| V | 550 | 0.020105 | 0.93489 | 0.45296 |
| V | 650 | 0.075641 | 0.76316 | 0.35185 |

| Angle | Equal case mean | Per-seed mean range | Ratio of sums |
|---|---:|---:|---:|
| 70° | 0.91586 | 0.91116–0.92072 | 0.88865 |
| 85° | 0.43680 | 0.43341–0.44016 | 0.42110 |

The ratio of sums weights cases by normal return. The range describes repeat variability,
not a confidence interval. Compare with the isolated skin contribution integrated over
incident directions at a fixed view, or check the reverse direction separately.
