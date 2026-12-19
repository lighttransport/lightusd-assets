#!/usr/bin/env python3
"""A hair tress for LightRT mtlxrender --spectral (EXT-005): camera-facing ribbons, one per fiber, with u along
the fiber (its direction is dP/du) and v across it (the renderer takes the fiber offset h = 2 v - 1), and a
light_hair_bsdf material per preset.
usage: make_tress.py <out dir> [strands, default 2500]. Writes tress.obj and <preset>.mtlx."""
import math, pathlib, sys
import numpy as np

out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
NS = int(sys.argv[2]) if len(sys.argv) > 2 else 2500
SEG, W = 48, 0.0025                       # segments per strand, ribbon width (fiber diameter)
rng = np.random.default_rng(1)
V, VT, F = [], [], []
for s in range(NS):
    x0 = rng.uniform(-0.3, 0.3); z0 = rng.uniform(-0.06, 0.06)   # a tress some fibers deep
    ph = rng.uniform(0, 2 * math.pi); amp = rng.uniform(0.005, 0.02); lam = rng.uniform(0.15, 0.3)
    pts = []
    for k in range(SEG + 1):
        t = k / SEG; y = 0.5 - 1.0 * t
        x = x0 * (1 + 0.15 * t) + amp * math.sin(2 * math.pi * y / lam + ph)
        z = z0 + 0.6 * amp * math.cos(2 * math.pi * y / lam + ph) - 0.05 * t * t
        pts.append((x, y, z))
    pts = np.array(pts)
    for k in range(SEG + 1):
        d = pts[min(k + 1, SEG)] - pts[max(k - 1, 0)]; d /= np.linalg.norm(d)
        side = np.cross(d, [0.0, 0.0, 1.0]); side /= np.linalg.norm(side)  # ribbon faces the camera (+z)
        base = len(V) + 1
        V.append(pts[k] - side * W / 2); V.append(pts[k] + side * W / 2)
        VT.append((k / SEG, 0.0)); VT.append((k / SEG, 1.0))
        if k:
            a, b, c, d2 = base - 2, base - 1, base, base + 1
            F.append((a, c, d2)); F.append((a, d2, b))
with open(out / "tress.obj", "w") as f:
    f.write("# hair tress: ribbons, u along the fiber, v across (make_tress.py)\no tress\n")
    f.writelines(f"v {p[0]:.6f} {p[1]:.6f} {p[2]:.6f}\n" for p in V)
    f.writelines(f"vt {t[0]:.5f} {t[1]:.5f}\n" for t in VT)
    f.writelines(f"f {a}/{a} {b}/{b} {c}/{c}\n" for a, b, c in F)
PRESETS = {  # as common/light_hair_spectral.hh preset()
    "black": dict(eumelanin=8.0, pheomelanin=0.4), "brown": dict(eumelanin=1.3, pheomelanin=0.25),
    "auburn": dict(eumelanin=0.6, pheomelanin=1.2), "blond": dict(eumelanin=0.3, pheomelanin=0.1, medulla=0.25),
    "red": dict(eumelanin=0.15, pheomelanin=2.0),
    "grey": dict(eumelanin=0.02, pheomelanin=0.0, medulla=0.35, medulla_scatter=40, voids=3.0),
    "dyed": dict(eumelanin=0.3, pheomelanin=0.1, dye="0.2, 0.3, 0.9, 1.4, 1.1, 0.4, 0.05, 0.02, 0.02")}
for name, p in PRESETS.items():
    ins = "\n".join(f'    <input name="{k}" type="{"floatarray" if k == "dye" else "float"}" value="{v}" />' for k, v in p.items())
    (out / f"{name}.mtlx").write_text(f'''<?xml version="1.0"?>
<materialx version="1.39">
  <light_hair_bsdf name="hair_bsdf" type="BSDF">
{ins}
  </light_hair_bsdf>
  <surface name="hair_surface" type="surfaceshader">
    <input name="bsdf" type="BSDF" nodename="hair_bsdf" />
  </surface>
  <surfacematerial name="M_hair" type="material">
    <input name="surfaceshader" type="surfaceshader" nodename="hair_surface" />
  </surfacematerial>
</materialx>
''')
print(f"{NS} strands, {len(F)} triangles -> {out}")
