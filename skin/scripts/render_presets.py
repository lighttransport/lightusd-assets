#!/usr/bin/env python3
"""Render the skin presets with LightRT's spectral path tracer (mtlxrender --spectral) and check the rendered
colour against the model. A sphere with only the subsurface lobe (skin_weight 1, specular off) in a uniform dome
of light L renders, for the skin lobe on a convex object, the capped angular integral times L per wavelength (f: LightRT's skin
angular factor, cosine-weighted mean 1, averaged over the measured disc); the expected linear sRGB is the CIE
integral of L rho times that mean, scaled by the render of a grey sphere under the same light (so the renderer's
light normalisation cancels). Also renders the RGB path (same colour as RGB albedo under D65, lightbsdf_surface)
to show the metamerism under A and F11.
usage: render_presets.py <mtlxrender dir> [spp] [renderer executable]   Writes reports/render_presets.md and out/presets_*.png (gitignored)."""
import json, math, pathlib, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_model as m, skin_optics as o, skin_colour as c
MR = pathlib.Path(sys.argv[1]); SPP = int(sys.argv[2]) if len(sys.argv) > 2 else 256
exe = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else MR / "mtlxrender"
cmf, ill = c.load(MR)
cal = json.loads((o.HERE / "model" / "skin_calibration.json").read_text())
x = np.array(json.loads((o.HERE / "model" / "skin_coeffs.json").read_text())["values"])
PRESETS = {"I": (0.02, 40, 0.02, 0.75), "III": (0.10, 60, 0.02, 0.75), "V": (0.27, 90, 0.02, 0.75)}
M = c.M_XYZ_TO_RGB
OUT = o.HERE / "out"; OUT.mkdir(exist_ok=True)

def sphere(path, nu=64, nv=32):
    with open(path, "w") as f:
        for j in range(nv + 1):
            th = math.pi * j / nv
            for i in range(nu + 1):
                ph = 2 * math.pi * i / nu; p = (math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))
                f.write("v %f %f %f\nvn %f %f %f\nvt %f %f\n" % (*p, *p, i / nu, j / nv))
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i + 1; b, cc, d = a + 1, a + nu + 1, a + nu + 2
                f.write(f"f {a}/{a}/{a} {cc}/{cc}/{cc} {b}/{b}/{b}\nf {b}/{b}/{b} {cc}/{cc}/{cc} {d}/{d}/{d}\n")

def doc(inner, cat="lightbsdf_spectral_surface"):
    return ('<?xml version="1.0"?><materialx version="1.39">' f'<{cat} name="s" type="surfaceshader">{inner}</{cat}>'
            '<surfacematerial name="m" type="material"><input name="surfaceshader" type="surfaceshader" nodename="s"/>'
            '</surfacematerial></materialx>')
fl = lambda n, v: f'<input name="{n}" type="float" value="{v}"/>'
def skin_doc(q):
    return doc(fl("base_weight", 0) + fl("specular_weight", 0) + fl("subsurface_weight", 1) + fl("skin_weight", 1)
               + fl("skin_melanin", q[0]) + fl("skin_eumelanin_share", cal["eumelanin_share"]) + fl("skin_epidermis_thickness", q[1])
               + fl("skin_blood_fraction", q[2]) + fl("skin_oxygenation", q[3]))
def white_doc(): return doc(fl("base_weight", 1) + '<input name="base_color" type="spectrum8" value="0.5"/>' + fl("specular_weight", 0))
def rgb_doc(rgb): return doc(fl("base_weight", 1) + f'<input name="base_color" type="color3" value="{rgb[0]:.6f}, {rgb[1]:.6f}, {rgb[2]:.6f}"/>'
                             + fl("specular_weight", 0) + fl("specular_roughness", 1), "lightbsdf_surface")

def render(tmp, name, text, light, spectral=True, png=None):
    p = pathlib.Path(tmp); (p / f"{name}.mtlx").write_text(text)
    cmd = [str(exe), "--obj", str(p / "ball.obj"), "--mtlx", str(p / f"{name}.mtlx"), "--out", str(p / f"{name}.exr"),
           "--srgb", str(png or p / f"{name}.png"), "--w", "64", "--h", "64", "--spp", str(SPP), "--threads", "8", "--hide-env",
           "--cam-eye", "0,0,4", "--cam-target", "0,0,0", "--cam-fov", "30", "--bounces", "4"]
    if spectral: cmd += ["--spectral", "--light-spectrum", light]
    subprocess.run(cmd, check=True, capture_output=True)
    return centre(p / f"{name}.exr")

def centre(exr):
    import OpenEXR
    a = np.asarray(OpenEXR.File(str(exr)).parts[0].channels["RGB"].pixels, np.float64)
    yy, xx = np.mgrid[0:64, 0:64]; d = (yy - 31.5) ** 2 + (xx - 31.5) ** 2 < 8 ** 2
    return a[d].mean(0)

ANG_A = 0.970  # skin.h LBS_SKIN_ANG_A
def ang(mu): return (1 - ANG_A * (1 - mu) ** 6) / (1 - ANG_A / 28)

def disc_f():
    """Mean of f(mu_o) over the centre-disc pixels: pinhole at (0,0,4) looking at the unit sphere, fov 30, 64 px."""
    t = math.tan(math.radians(15)); acc = []
    for yy in range(64):
        for xx in range(64):
            if (yy - 31.5) ** 2 + (xx - 31.5) ** 2 >= 64: continue
            d = np.array([(xx + 0.5 - 32) / 32 * t, -(yy + 0.5 - 32) / 32 * t, -1.0]); d /= np.linalg.norm(d)
            e = np.array([0, 0, 4.0]); b = e @ d; s = b * b - (e @ e - 1); h = e + (-b - math.sqrt(s)) * d
            acc.append(ang(float(-(h @ d))))
    return np.array(acc)
FDISC = disc_f()

def dome_response(rho):
    # No coat, specular weight zero, default roughness .3. Normal throughput
    # cancels against the grey reference, but the incidence cap remains.
    mu = (np.arange(4096) + .5) / 4096
    x = 1 - mu
    a = .3**2
    b = .017 + .044*x + .122*x*x + 1.16*x**5/(1+(.74*a+7.7*a*a)/(mu+.087))
    cap = np.clip(1 - np.maximum(2-64*mu, b), 0, 1) / .983
    # At these near-normal views To exceeds every target. Average the
    # symmetric clipped lobe over incidence with the cosine measure.
    factors, counts = np.unique(FDISC, return_counts=True)
    return sum(n * (np.minimum(rho[:,None]*f*ang(mu), cap) @ (2*mu/len(mu)))
               for f,n in zip(factors, counts)) / len(FDISC)

def predicted(rho, light, white_rgb):
    ob = c.Obs(cmf, ill[light]); xyzw = ob.white
    s = white_rgb[1] / (0.5 * (M @ xyzw)[1])   # grey (spectrum8 0.5) sphere
    return s * (M @ ob.xyz(dome_response(rho)))

with tempfile.TemporaryDirectory() as tmp:
    sphere(pathlib.Path(tmp) / "ball.obj")
    out = ["# Skin presets rendered with mtlxrender --spectral\n",
           f"Sphere, subsurface lobe only (skin_weight 1), uniform dome, {SPP} spp, mean over the centre disc of the linear "
           f"EXR output. Expected: CIE integral of light x model albedo x the capped reciprocal angular response over the disc, "
           "scaled by the render of a grey (0.5) sphere under the same light. RGB path: lightbsdf_surface with the preset's D65 linear sRGB "
           "albedo under the white RGB dome, relit by the light's white (RGB product); dE00 against the spectral reference.\n",
           "| preset | light | rendered (spectral) | expected | max abs diff | RGB-path dE00 vs spectral |", "|---|---|---|---|---|---|"]
    for name, q in PRESETS.items():
        rho = m.rho(x, c.NM, q[0], cal["eumelanin_share"], q[1] * 1e-4, q[2], q[3], cal["kb"], cal["ad"], cal.get("vd", 0.0))
        d65 = c.Obs(cmf, ill["D65"]); rgb65 = M @ d65.xyz(rho)
        for light in ("D65", "A", "F11"):
            w = render(tmp, f"white_{light}", white_doc(), light)
            r = render(tmp, f"skin_{name}_{light}", skin_doc(q), light, png=OUT / f"presets_{name}_{light}.png")
            e = predicted(rho, light, w)
            ob = c.Obs(cmf, ill[light]); wr = (M @ ob.white) / (M @ d65.white)
            rgbp = rgb65 * wr
            de = c.de2000(ob.lab(ob.xyz(rho)), ob.lab(np.linalg.solve(M, rgbp)))
            out.append(f"| {name} | {light} | {np.round(r, 4).tolist()} | {np.round(e, 4).tolist()} | {np.abs(r - e).max():.4f} | {de:.2f} |")
            print(out[-1], flush=True)
(o.HERE / "reports" / "render_presets.md").write_text("\n".join(out) + "\n")
