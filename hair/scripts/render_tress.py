#!/usr/bin/env python3
"""Renders the make_tress.py tress with LightRT mtlxrender --spectral (multiple scattering, 64 bounces):
  1. furnace: fibers without pigment under the uniform grey dome must average at most the dome radiance;
  2. every preset under D65, A and F11 (--light-spectrum), sun plus sky; mean linear sRGB of the tress.
usage: render_tress.py <mtlxrender binary> <work dir> [--tubes]. Writes reports/render_tress.md (ribbons) or
reports/render_tress_tubes.md (6-sided tubes, mtlxrender --hair-tubes)."""
import pathlib, subprocess, sys
import numpy as np
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parents[1]
exe, work = sys.argv[1], pathlib.Path(sys.argv[2])
TUBES = "--tubes" in sys.argv[3:]
subprocess.run([sys.executable, str(HERE / "scripts" / "make_tress.py"), str(work)] + (["--tubes"] if TUBES else []), check=True)
TUBE_R = "0.00125"                         # make_tress.py W / 2
OBJ, GEO = (work / "tress_tubes.obj", ["--hair-tubes", TUBE_R]) if TUBES else (work / "tress.obj", [])
CAM = ["--cam-eye", "0,0,1.6", "--cam-target", "0,0,0", "--cam-fov", "40", "--threads", "8"]
def render(mtlx, png, extra, spp, size=160, exposure=0.25):
    subprocess.run([exe, "--obj", str(OBJ), "--mtlx", str(mtlx), "--spectral", "--w", str(size), "--h", str(size),
                    "--spp", str(spp), "--srgb", str(png), "--exposure", str(exposure), "--out", str(work / "tmp.exr")] + CAM + GEO + extra,
                   check=True, capture_output=True)
    a = np.asarray(Image.open(png)).astype(float) / 255
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4) / exposure
t = (work / "grey.mtlx").read_text()
import re
t = re.sub(r'name="(eumelanin|pheomelanin)" type="float" value="[^"]*"', r'name="\1" type="float" value="0"', t)
(work / "white.mtlx").write_text(t)
img = render(work / "white.mtlx", work / "white.png", ["--bounces", "64"], 256)
bg = img[5:20, 5:20].mean((0, 1)); hair = img[50:110, 50:110].mean((0, 1)) / bg
out = ["# LightHairBSDF tress in LightRT mtlxrender --spectral\n",
       ("Tube tress from `scripts/make_tress.py --tubes` (6-sided tubes; mtlxrender --hair-tubes: h from the radial "
        "normal, rays leave past the fiber's chord)." if TUBES else
        "Ribbon tress from `scripts/make_tress.py` (2500 fibers, several fibers deep); fiber direction dP/du, offset "
        "h = 2v - 1.") + " Path tracing with 64 bounces (multiple scattering between fibers).\n",
       f"Furnace (no pigment; medulla 0.35, voids 3; uniform grey dome, 256 spp): tress / dome = "
       f"{hair[0]:.4f}, {hair[1]:.4f}, {hair[2]:.4f} (R, G, B); it must not exceed 1.\n",
       "Mean linear sRGB of the tress centre (sun and sky, 128 spp; white balance is the renderer's D65 output, so "
       "A and F11 show the light's colour too):\n",
       "| preset | D65 | A | F11 |", "|---|---|---|---|"]
for name in ["black", "brown", "auburn", "blond", "red", "grey", "dyed"]:
    row = []
    for light in ["D65", "A", "F11"]:
        im = render(work / f"{name}.mtlx", work / f"{name}_{light}.png", ["--sky", "--sun", "--bounces", "64", "--light-spectrum", light], 128, exposure=0.5)
        c = im[50:110, 50:110].mean((0, 1)); row.append(f"{c[0]:.3f} / {c[1]:.3f} / {c[2]:.3f}")
    out.append(f"| {name} | " + " | ".join(row) + " |")
(HERE / "reports" / ("render_tress_tubes.md" if TUBES else "render_tress.md")).write_text("\n".join(out) + "\n")
print("\n".join(out))
