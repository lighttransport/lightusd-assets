#!/usr/bin/env python3
"""Cuticle tilt: fiber_mc with tilted surface facets against the longitudinal shifts LightHairBSDF takes from
chiang_hair_bsdf (theta_i shifted by (2 - 3p) alpha for lobe p, i.e. the cone of lobe p moves by
-(2 - 3p) alpha in theta_o + theta_i: R -2a, TT +a, TRT +4a, in the MC's sign convention below).
The MC's facets turn the normal toward +z, which in its convention moves R by +, TT and TRT by -; the
table reports MC shift / (Chiang's magnitude with that sign), so 1 is agreement. Also the lobe energies'
change with the tilt. Writes reports/cuticle_tilt.md."""
import pathlib, subprocess
import numpy as np
HERE = pathlib.Path(__file__).resolve().parents[1]
MC = str(HERE / "mc" / "fiber_mc")
def run(alpha, cases):
    inp = "".join(f"{sa} 0 0 0 0 0 {th}\n" for sa, th in cases)
    out = subprocess.run([MC, "400000", "1", "8", str(alpha)], input=inp, capture_output=True, text=True, check=True).stdout
    return [np.array([float(v) for v in l.split()]) for l in out.strip().split("\n")]
cases = [(sa, th) for sa in (0.2, 1.0) for th in (0, 10, 30, 50)]
base = run(0.0, cases)
out = ["# Cuticle tilt: fiber Monte Carlo against chiang_hair_bsdf's lobe shifts\n",
       "fiber_mc with the surface normal tilted by alpha (all surface events), 4e5 photons per case, offset h uniform. "
       "Shift = energy-weighted mean of theta_o + theta_i minus its untilted value. Expected magnitudes: "
       "R 2 alpha, TT alpha, TRT 4 alpha (chiang_hair_bsdf / Marschner et al.); ratio 1 is agreement.\n",
       "| alpha | sigma_a | theta_i | R shift / 2a | TT shift / a | TRT shift / 4a | energy change R, TT, TRT, TRRT |",
       "|---|---|---|---|---|---|---|"]
ratios = []
for a in (2.0, 3.0, 5.0):
    tl = run(a, cases)
    for (sa, th), b, t in zip(cases, base, tl):
        sh = t[-4:] - 2 * th
        r = (sh[0] / (2 * a), -sh[1] / a, -sh[2] / (4 * a))
        ratios.append(r)
        de = t[:4] - b[:4]
        out.append(f"| {a:g} | {sa:g} | {th:g} | {r[0]:.2f} | {r[1]:.2f} | {r[2]:.2f} | "
                   + ", ".join(f"{v:+.4f}" for v in de) + " |")
R = np.array(ratios)
# facet-calibrated shift factors: k_R constant, k_TT and k_TRT = k0 + k1 (1 / cos theta - 1)
Gc = np.array([1 / np.cos(np.radians(th)) - 1 for a in (2.0, 3.0, 5.0) for sa, th in cases])
A = np.stack([np.ones_like(Gc), Gc], 1)
ktt = np.linalg.lstsq(A, R[:, 1], rcond=None)[0]; ktrt = np.linalg.lstsq(A, R[:, 2], rcond=None)[0]; kr = float(R[:, 0].mean())
import json
(HERE / "model" / "tilt_coeffs.json").write_text(json.dumps(dict(kR=kr, kTT=list(ktt), kTRT=list(ktrt)), indent=1))
fitres = np.abs(np.stack([R[:, 0] - kr, R[:, 1] - A @ ktt, R[:, 2] - A @ ktrt], 1)).max(0)
out += ["", f"Mean ratio over all cases: R {R[:, 0].mean():.2f}, TT {R[:, 1].mean():.2f}, TRT {R[:, 2].mean():.2f} "
        f"(range R {R[:, 0].min():.2f}-{R[:, 0].max():.2f}, TT {R[:, 1].min():.2f}-{R[:, 1].max():.2f}, "
        f"TRT {R[:, 2].min():.2f}-{R[:, 2].max():.2f}).", "",
        f"Facet-calibrated factors (model/tilt_coeffs.json, used when light_hair_bsdf facet_shifts is on): k_R = {kr:.3f}, "
        f"k_TT = {ktt[0]:.3f} + {ktt[1]:.3f} (1/cos theta - 1), k_TRT = {ktrt[0]:.3f} + {ktrt[1]:.3f} (1/cos theta - 1); "
        f"largest residual of the ratio: R {fitres[0]:.3f}, TT {fitres[1]:.3f}, TRT {fitres[2]:.3f}.", "",
        "Reading: the shifts have chiang_hair_bsdf's signs and order, but not its sizes once averaged over the "
        "offset h. TRT is close (about 1.1-1.3 times 4 alpha, growing with inclination). TT moves about 1.3 times "
        "alpha near normal inclination and twice alpha at 50 degrees. R moves about 0.6 times 2 alpha: 2 alpha is "
        "the shift at normal incidence on the facet (h = 0), and it shrinks toward grazing offsets, where "
        "Fresnel puts most of R's energy. LightHairBSDF keeps chiang_hair_bsdf's shifts (the node's normative "
        "behaviour) by default, so its highlight positions differ from this facet model by these factors; with "
        "facet_shifts on it uses the calibrated factors above. The tilt also "
        "moves energy: up to +0.034 into R at 50 degrees inclination for alpha 5, which the energy fit (made "
        "without tilt) does not include."]
(HERE / "reports" / "cuticle_tilt.md").write_text("\n".join(out) + "\n")
print("\n".join(out[-4:]))
