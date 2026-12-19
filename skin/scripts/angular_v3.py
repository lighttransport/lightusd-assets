"""V3 directional-hemispherical reflectance check. Run after compiling mc/skin_mcn."""
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skin_optics as o

SEEDS = [5, 17, 29, 41]
ANGLES = [70, 85]
PRESETS = [("I", .02, 40), ("III", .10, 60), ("V", .27, 90)]
WL = np.array([450., 550., 650.])


def measure():
    cal = json.loads((o.HERE / "model/skin_calibration.json").read_text())
    lines = []
    for _, fm, de in PRESETS:
        layers = o.layers_cal(WL, fm, cal["eumelanin_share"], .02, .75, cal["kb"], cal["ad"], cal["vd"])
        lines.extend(f"2 {e} {s} 0.8 1.40 {de*1e-4} {d} {t} 0.8 1.38 0" for e, s, d, t in zip(*layers))

    def run(angle, seed):
        cmd = [str(o.HERE / "mc/skin_mcn"), "100000", str(seed), "12", str(math.cos(math.radians(angle)))]
        result = subprocess.check_output(cmd, input="\n".join(lines)+"\n", text=True)
        return [float(row.split()[0]) for row in result.splitlines()]

    rows = []
    for seed in SEEDS:
        normal = run(0, seed)
        for angle in ANGLES:
            rows.append([seed, angle, *normal, *run(angle, seed)])
    return np.array(rows)


def report(rows):
    out = ["# Angular response with v3 vessel packaging", "",
           "External directional incidence, all diffuse exits integrated. Each row uses the ratio of",
           "mean returned weights at the given angle and normal incidence. Four runs of 100,000",
           "photons per case, seeds 5/17/29/41, 12 threads. Blood 0.02, oxygenation 0.75,",
           "eumelanin share 0.9, diameter 15 µm. The smooth MC boundary has no roughness control.",
           "", "| Preset | nm | R(0) | R(70)/R(0) | R(85)/R(0) |", "|---|---:|---:|---:|---:|"]
    summaries = []
    ratios = []
    for angle in ANGLES:
        data = rows[rows[:, 1] == angle]
        assert data.shape == (len(SEEDS), 20) and np.array_equal(data[:, 0], SEEDS)
        normal, tilted = np.split(data[:, 2:], 2, axis=1)
        r = tilted.mean(0) / normal.mean(0)
        ratios.append(r)
        repeat = (tilted / normal).mean(1)
        summaries.append(f"| {angle}° | {r.mean():.5f} | {repeat.min():.5f}–{repeat.max():.5f} | "
                         f"{tilted.sum()/normal.sum():.5f} |")
    for i, (name, _, _) in enumerate(PRESETS):
        for j, nm in enumerate(WL):
            k = 3*i+j
            out.append(f"| {name} | {nm:g} | {normal[:, k].mean():.6f} | {ratios[0][k]:.5f} | {ratios[1][k]:.5f} |")
    out += ["", "| Angle | Equal case mean | Per-seed mean range | Ratio of sums |",
            "|---|---:|---:|---:|", *summaries, "",
            "The ratio of sums weights cases by normal return. The range describes repeat variability,",
            "not a confidence interval. Compare with the isolated skin contribution integrated over",
            "incident directions at a fixed view, or check the reverse direction separately."]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    (o.HERE / "reports/angular_v3.md").write_text(report(measure()))
