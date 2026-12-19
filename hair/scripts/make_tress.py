#!/usr/bin/env python3
"""A hair tress for LightRT mtlxrender --spectral (EXT-005): camera-facing ribbons, one per fiber, with u along
the fiber (its direction is dP/du) and v across it (the renderer takes the fiber offset h = 2 v - 1), and a
light_hair_bsdf material per preset.
With --tubes, each fiber is a 6-sided tube of radius W/2 with radial vertex normals (render with
mtlxrender --hair-tubes <W/2>), which presents its full width from every direction as a cylinder does.
usage: make_tress.py <out dir> [strands, default 2500] [--tubes]. Writes tress.obj or tress_tubes.obj and <preset>.mtlx."""
import math, pathlib, sys
import numpy as np

out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
TUBES = "--tubes" in sys.argv
args = [a for a in sys.argv[1:] if a != "--tubes"]
NS = int(args[1]) if len(args) > 1 else 2500
SEG, W = 48, 0.0025                       # segments per strand, ribbon width (fiber diameter)
rng = np.random.default_rng(1)
V, VT, F, VN = [], [], [], []
K = 6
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
        if not TUBES:
            base = len(V) + 1
            V.append(pts[k] - side * W / 2); V.append(pts[k] + side * W / 2)
            VT.append((k / SEG, 0.0)); VT.append((k / SEG, 1.0))
            if k:
                a, b, c, d2 = base - 2, base - 1, base, base + 1
                F.append((a, c, d2)); F.append((a, d2, b))
        else:
            up = np.cross(side, d)
            base = len(V) + 1
            for j in range(K):
                ang = 2 * math.pi * j / K; n = math.cos(ang) * side + math.sin(ang) * up
                V.append(pts[k] + n * W / 2); VN.append(n); VT.append((k / SEG, j / K))
            if k:
                for j in range(K):
                    a0, a1 = base - K + j, base - K + (j + 1) % K
                    b0, b1 = base + j, base + (j + 1) % K
                    F.append((a0, b0, b1)); F.append((a0, b1, a1))
with open(out / ("tress_tubes.obj" if TUBES else "tress.obj"), "w") as f:
    f.write("# hair tress: u along the fiber (make_tress.py)\no tress\n")
    f.writelines(f"v {p[0]:.6f} {p[1]:.6f} {p[2]:.6f}\n" for p in V)
    f.writelines(f"vt {t[0]:.5f} {t[1]:.5f}\n" for t in VT)
    if TUBES:
        f.writelines(f"vn {n[0]:.5f} {n[1]:.5f} {n[2]:.5f}\n" for n in VN)
        f.writelines(f"f {a}/{a}/{a} {b}/{b}/{b} {c}/{c}/{c}\n" for a, b, c in F)
    else:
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
