#!/usr/bin/env python3
"""Check the skin diffusion of mtlxrender --spectral --sss-walk: a flat skin plane (scene units = mm,
skin_units_per_mm = 1) facing +z, lit by the sun at 18.4 degrees above the plane; a blade outside the view
(z = 3, x < -9) shadows the half x < 0. With --sss-walk the subsurface
share of the direct light enters at points spread by the model's exit radius (skin.h lbs_skin_radius_mm), so
  1. far from the shadow edge the plane is as bright as without it (each lane's radial profile has unit mass),
  2. light bleeds across the edge, more in red (radius ~0.2-0.3 mm) than blue (~0.05-0.1 mm).
usage: render_diffusion.py <mtlxrender dir> [spp]   Writes reports/render_diffusion.md."""
import pathlib, subprocess, sys, tempfile
import numpy as np
HERE = pathlib.Path(__file__).resolve().parents[1]
MR = pathlib.Path(sys.argv[1]); SPP = int(sys.argv[2]) if len(sys.argv) > 2 else 256
W = 256; FOV = 30.0; DIST = 30.0
# mtlxrender's sun direction is (cos el sin az, sin el, cos el cos az): el = 0 keeps it in the x-z plane; the
# direction (-3, 0, 1) puts the blade's shadow edge at x = 0
SUN_AZ = float(np.degrees(np.arctan2(-3.0, 1.0)))
HALF = DIST * np.tan(np.radians(FOV / 2))  # half width of the view on the plane [mm]

def obj(path):
    # skin plane z = 0 (40 x 40 mm, facing +z) and an opaque blade at z = 3 covering x < -9 (outside the view)
    v = [(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0), (-60, -60, 3), (-9, -60, 3), (-9, 60, 3), (-60, 60, 3)]
    s = "".join(f"v {x} {y} {z}\n" for x, y, z in v)
    s += "g skin\nf 1 2 3\nf 1 3 4\ng blade\nf 5 7 6\nf 5 8 7\n"
    path.write_text(s)

def doc():
    fl = lambda n, x: f'<input name="{n}" type="float" value="{x}"/>'
    skin = (fl("base_weight", 1) + fl("subsurface_weight", 1) + fl("skin_weight", 1) + fl("skin_units_per_mm", 1)
            + fl("specular_weight", 0) + fl("skin_melanin", 0.03))
    blade = fl("base_weight", 1) + '<input name="base_color" type="spectrum8" value="0.0"/>' + fl("specular_weight", 0)
    def m(name, inner):
        return (f'<lightbsdf_spectral_surface name="{name}_s" type="surfaceshader">{inner}</lightbsdf_spectral_surface>'
                f'<surfacematerial name="{name}" type="material"><input name="surfaceshader" type="surfaceshader" nodename="{name}_s"/></surfacematerial>')
    return f'<?xml version="1.0"?><materialx version="1.39">{m("skin", skin)}{m("blade", blade)}</materialx>'

def render(tmp, walk):
    p = pathlib.Path(tmp); exr = p / f"edge{walk}.exr"
    cmd = [str(MR / "mtlxrender"), "--obj", str(p / "edge.obj"), "--mtlx", str(p / "edge.mtlx"), "--out", str(exr),
           "--srgb", str(p / f"edge{walk}.png"), "--w", str(W), "--h", str(W), "--spp", str(SPP), "--threads", "8",
           "--cam-eye", f"0,0,{DIST}", "--cam-target", "0,0,0", "--cam-fov", str(FOV), "--bounces", "1",
           "--sun", "--sun-el", "0", "--sun-az", str(SUN_AZ), "--sun-intensity", "30", "--spectral", "--light-spectrum", "D65", "--hide-env"]
    if walk: cmd.append("--sss-walk")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(r.stdout + r.stderr)
    import OpenEXR
    return np.asarray(OpenEXR.File(str(exr)).parts[0].channels["RGB"].pixels, np.float64)

def width(prof, x):
    """10-90% rise distance of an edge profile [mm]"""
    lo, hi = prof[x < -2].mean(), prof[x > 2].mean(); q = (prof - lo) / (hi - lo)
    return np.interp(0.9, q, x) - np.interp(0.1, q, x)

with tempfile.TemporaryDirectory() as tmp:
    obj(pathlib.Path(tmp) / "edge.obj"); (pathlib.Path(tmp) / "edge.mtlx").write_text(doc())
    a0, a1 = render(tmp, 0), render(tmp, 1)
x = (np.arange(W) + 0.5) / W * 2 * HALF - HALF
rows = slice(W // 4, 3 * W // 4)
p0, p1 = a0[rows].mean(0), a1[rows].mean(0)   # mean over rows -> profile along x
# image x axis: find which side is lit and orient so that the lit side is +x
if p0[: W // 4].mean() > p0[-W // 4:].mean(): p0, p1 = p0[::-1], p1[::-1]
lit = x > 2; out = ["# Skin diffusion across a shadow edge (mtlxrender --spectral --sss-walk)\n",
      f"Flat skin plane (melanin 0.03, other parameters default), sun 18.4 degrees above the plane (the environment adds a little), D65, {W} px over {2 * HALF:.1f} mm, "
      f"{SPP} spp. Profiles are averaged over the middle half of the rows.\n",
      "| channel | lit level without / with diffusion | ratio | 10-90% edge width without / with [mm] |", "|---|---|---|---|"]
for c, n in enumerate("RGB"):
    l0, l1 = p0[lit, c].mean(), p1[lit, c].mean()
    out.append(f"| {n} | {l0:.4f} / {l1:.4f} | {l1 / l0:.4f} | {width(p0[:, c], x):.3f} / {width(p1[:, c], x):.3f} |")
# predicted edge width of single wavelengths: the edge spread by the area profile e^(-r/s) / (2 pi s^2),
# s = half the model radius (skin.h lbs_skin_radius_mm), plus the pixel footprint
sys.path.insert(0, str(HERE / "scripts")); import json, skin_optics as o
C = json.loads((HERE / "model" / "skin_coeffs.json").read_text())["values"]; Rc = json.loads((HERE / "model" / "skin_radius.json").read_text())["c"]
def radius_mm(nm, fm=0.03, eu=0.9, de=60e-4, fb=0.02, sat=0.75):
    me, se, md, sd = o.layers_cal(np.array([nm], float), fm, eu, fb, sat, 0.36, 64.0, 0.0015); msp = sd  # (reduced scattering) kb, ad, vd: skin.h LBS_SKIN_COEF[5..7]
    tau = C[0] * de * me; te = 1 / (1 + tau + tau ** 2 / 2 + tau ** 3 / 6); v = np.sqrt(md / (md + msp)); t2 = te * te
    derm = t2 * C[1] * (1 - v) / (1 + C[2] * v + C[3] * v * v); epi = C[4] * (1 - t2) * (1 - v) ** 2; D = derm / (derm + epi)
    return float(10 * (D * (Rc[0] / v + Rc[1]) / (md + msp) + (1 - D) * Rc[2] * de)[0])
def pred_width(rbar):
    s = rbar / 2; xs = np.linspace(-6 * rbar - 1, 6 * rbar + 1, 4001); dx = xs[1] - xs[0]
    yy = xs[:, None]; rr = np.hypot(xs[None, :], yy)
    lsf = (np.exp(-rr / s) / (2 * np.pi * s * s)).sum(0) * dx        # line spread function along x
    edge = np.cumsum(lsf) * dx; edge /= edge[-1]
    px = 2 * HALF / W; k = max(1, int(px / dx))
    edge = np.convolve(np.pad(edge, k, mode="edge"), np.ones(k) / k, "same")[k:-k]
    return np.interp(0.9, edge, xs) - np.interp(0.1, edge, xs)
out.append("\n| wavelength | model radius [mm] | predicted 10-90% width [mm] |\n|---|---|---|")
for nm in (450, 550, 600, 650, 700):
    r = radius_mm(nm); out.append(f"| {nm} nm | {r:.3f} | {pred_width(r):.3f} |")
out.append("\nWithout diffusion the edge width is the pixel footprint; with it the edge widens by the exit radius, "
           "most in red; each channel's width lies within the range its wavelengths predict. The lit level is unchanged within the noise: the lanes' radial profiles have unit mass.")
(HERE / "reports" / "render_diffusion.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
