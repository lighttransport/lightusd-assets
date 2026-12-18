#!/usr/bin/env python3
"""Spectral BRDF -> spectral EXR stacks (one per incident angle) + USD stub.

  convert_brdf.py rgl  material_spec.bsdf out_dir [--theta-i 0,30,60] [--res 64]     needs mitsuba 3 (scalar_spectral)
  convert_brdf.py synthetic out_dir                                                  analytic Lambertian, no dependencies (self-test)

Layout of each EXR: a (theta_o, phi_o) lat-long image of the cosine-weighted BRDF  f(wi, wo) * cos(theta_o)  at 5 nm bands
over the source's range (RGL: 360-1000 nm, 'spectral' tensor); incident direction in the file name and in the USD stub.
Do not treat the result as a reflectance texture: it is one slice of a 4D function. Keep outputs out of Git (large).
STATUS: 'rgl' needs mitsuba and the (large, licence-unspecified) RGL files and was NOT run in this repository;
'synthetic' is exercised by tests/test_converters.py.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import write_raw, to_exr, usd_stub


def planes_synthetic(res, wls, theta_i):
    for w in wls:
        refl = 0.2 + 0.6 * (w - wls[0]) / (wls[-1] - wls[0])
        yield [refl / math.pi * max(0.0, math.cos((j + 0.5) / res * math.pi / 2)) for j in range(res) for i in range(2 * res)]


def planes_mitsuba(path, res, wls, theta_i):
    import mitsuba as mi
    mi.set_variant("scalar_spectral")
    bsdf = mi.load_dict({"type": "measured", "filename": path})
    ti = math.radians(theta_i)
    wi = mi.Vector3f(math.sin(ti), 0, math.cos(ti))
    for w in wls:
        plane = []
        for j in range(res):
            to = (j + 0.5) / res * math.pi / 2
            for i in range(2 * res):
                po = (i + 0.5) / (2 * res) * 2 * math.pi
                wo = mi.Vector3f(math.sin(to) * math.cos(po), math.sin(to) * math.sin(po), math.cos(to))
                si = mi.SurfaceInteraction3f(); si.wi = wi; si.wavelengths = mi.Color0f(w) if hasattr(mi, "Color0f") else [w]
                ctx = mi.BSDFContext(); v = bsdf.eval(ctx, si, wo)
                plane.append(float(v[0]))
        yield plane


def main(a):
    mode = a[0]; res = 16 if mode == "synthetic" else 64
    wls = [360 + 5 * i for i in range(129)] if mode == "rgl" else [400 + 10 * i for i in range(31)]
    thetas = [0, 30, 60]
    if "--theta-i" in a: thetas = [float(x) for x in a[a.index("--theta-i") + 1].split(",")]
    if "--res" in a: res = int(a[a.index("--res") + 1])
    out = a[2] if mode == "rgl" else a[1]
    os.makedirs(out, exist_ok=True)
    name = os.path.splitext(os.path.basename(a[1]))[0] if mode == "rgl" else "lambertian_synthetic"
    for t in thetas:
        gen = planes_mitsuba(a[1], res, wls, t) if mode == "rgl" else planes_synthetic(res, wls, t)
        raw = os.path.join(out, f"{name}_ti{int(t)}.f32"); write_raw(raw, gen)
        exr = raw[:-4] + ".exr"
        to_exr(raw, 2 * res, res, len(wls), wls[0], wls[1] - wls[0], exr, fourier=False); os.remove(raw)
        usd_stub(raw[:-4] + ".usda", f"{name}_ti{int(t)}", exr, wls[0], wls[1] - wls[0], len(wls), "emission",
                 f'        double thetaIncidentDegrees = {t}\n        string content = "BRDF * cos(theta_o), latlong (theta_o rows, phi_o columns)"\n')

if __name__ == "__main__":
    if len(sys.argv) < 3 and not (len(sys.argv) == 3 and sys.argv[1] == "synthetic"): raise SystemExit(__doc__)
    main(sys.argv[1:])
