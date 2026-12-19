#!/usr/bin/env python3
"""Tress reflectance as a function of fiber absorption, by path tracing (LightRT mtlxrender --spectral, tubes,
256 bounces): a flat dye of absorption sigma (no melanin, no medulla), uniform grey dome, frontal camera.
R(sigma) = tress / dome. Used by validate_cave.py as its physically rendered swatch model.
usage: render_curve.py <mtlxrender> <work dir>. Writes model/tress_curve.json."""
import json, pathlib, subprocess, sys
import numpy as np
from PIL import Image
HERE = pathlib.Path(__file__).resolve().parents[1]
exe, work = sys.argv[1], pathlib.Path(sys.argv[2]); work.mkdir(parents=True, exist_ok=True)
if not (work / "tress_tubes.obj").exists():
    subprocess.run([sys.executable, str(HERE / "scripts" / "make_tress.py"), str(work), "--tubes"], check=True)
SIG = [0.0, 0.02, 0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0]
R = []
for s in SIG:
    dye = ", ".join([f"{s:g}"] * 9)
    (work / "curve.mtlx").write_text(f'''<?xml version="1.0"?>
<materialx version="1.39">
  <light_hair_bsdf name="hair_bsdf" type="BSDF">
    <input name="eumelanin" type="float" value="0" /><input name="pheomelanin" type="float" value="0" />
    <input name="dye" type="floatarray" value="{dye}" />
  </light_hair_bsdf>
  <surface name="hair_surface" type="surfaceshader"><input name="bsdf" type="BSDF" nodename="hair_bsdf" /></surface>
  <surfacematerial name="M_hair" type="material"><input name="surfaceshader" type="surfaceshader" nodename="hair_surface" /></surfacematerial>
</materialx>''')
    subprocess.run([exe, "--obj", str(work / "tress_tubes.obj"), "--mtlx", str(work / "curve.mtlx"), "--hair-tubes", "0.00125",
                    "--spectral", "--w", "160", "--h", "160", "--spp", "256", "--bounces", "256", "--threads", "8",
                    "--cam-eye", "0,0,1.6", "--cam-target", "0,0,0", "--cam-fov", "40", "--srgb", str(work / "c.png"),
                    "--exposure", "0.25", "--out", str(work / "c.exr")], check=True, capture_output=True)
    a = np.asarray(Image.open(work / "c.png")).astype(float) / 255
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    r = float(lin[50:110, 50:110].mean() / lin[5:20, 5:20].mean()); R.append(r)
    print(f"sigma {s:g}: R {r:.4f}", flush=True)
(HERE / "model" / "tress_curve.json").write_text(json.dumps(dict(sigma=SIG, R=R, note="tubes, 2500 fibers, 256 bounces, uniform dome"), indent=1))
