#!/usr/bin/env python3
"""Integrate illuminant SPD x material reflectance x observer/camera response over wavelength (stdlib only).

  python3 examples/python/integrate.py

Data used (all from this repository):
  * CIE 1931 2-degree colour-matching functions        physlight/src/.../CIE_xyz_1931_2deg.csv   (CIE, CC BY-SA 4.0)
  * Illuminant A: analytic Planck 2856 K;  FL2: CIE fluorescent table (column order inferred; see physlight/PROVENANCE.md)
  * Materials: Au, Ag, Cu normal-incidence reflectance from refractiveindex.info n,k  R = ((n-1)^2+k^2)/((n+1)^2+k^2)
    (CC0; derived quantity, not a measured reflectance)
  * Camera: Canon EOS R5 relative sensitivities (physlight/usd/camera_Canon_EOS_R5.usda; relative, not absolute QE)
Normalisation, stated: XYZ scaled so that a perfect white diffuser (reflectance 1) under each illuminant has Y = 100;
camera RGB divided by the green response of the white. No colour transform or white balance beyond that.
"""
import csv, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))


def load_cmf():
    p = f"{REPO}/physlight/src/docs/tex/figures_src/data/cie/CIE_xyz_1931_2deg.csv"
    rows = [[float(x) for x in r] for r in csv.reader(open(p)) if r]
    return [r[0] for r in rows], [r[1:4] for r in rows]


def flat_grid(a=360, b=830): return list(range(a, b + 1))


def integrate_xyz(wl, xyz, E, R):
    X = Y = Z = 0.0
    for l, (x, y, z) in zip(wl, xyz):
        s = E(l) * R(l); X += s * x; Y += s * y; Z += s * z
    return X, Y, Z   # 1 nm step: sums equal integrals


def planck(T):
    c2 = 1.4388e7  # nm K
    return lambda l: (l ** -5) / (math.exp(c2 / (l * T)) - 1)


def table(wl, vals):
    """linear interpolation on an arbitrary ascending grid; held at the ends (the integration range is inside the data here)."""
    import bisect
    def f(l):
        if l <= wl[0]: return vals[0]
        if l >= wl[-1]: return vals[-1]
        i = bisect.bisect_right(wl, l) - 1; t = (l - wl[i]) / (wl[i + 1] - wl[i]); return vals[i] + t * (vals[i + 1] - vals[i])
    return f


def read_usd(path, name, attr):
    t = open(path, encoding="utf-8").read()
    i = t.index(f'def Scope "{name}"'); m = re.search(rf"float2\[\] wavelength:{attr}(?::\w+)? = \[(.*?)\]", t[i:], re.S)
    pts = [(float(a), float(b)) for a, b in re.findall(r"\(([^,()]+), ([^,()]+)\)", m.group(1))]
    return [p[0] for p in pts], [p[1] for p in pts]


def main():
    wl, cmf = load_cmf()
    fl = [[float(x) for x in r] for r in csv.reader(open(f"{REPO}/physlight/src/docs/tex/figures_src/data/cie/CIE_illum_FLs.csv")) if r]
    illum = {"A (Planck 2856 K)": planck(2856), "FL2 (CIE table)": table([r[0] for r in fl], [r[2] for r in fl])}
    ri = f"{REPO}/spectral/open/refractiveindex/usd/metals.usda"
    mats = {}
    for m in ("Au", "Ag", "Cu"):
        nw, nv = read_usd(ri, m, "ior"); kw, kv = read_usd(ri, m, "extinction")
        n_, k_ = table(nw, nv), table(kw, kv)
        mats[m] = (lambda l, n_=n_, k_=k_: ((n_(l) - 1) ** 2 + k_(l) ** 2) / ((n_(l) + 1) ** 2 + k_(l) ** 2))
    cam = f"{REPO}/physlight/usd/camera_Canon_EOS_R5.usda"
    crv = {c: table(*read_usd(cam, c, "sensitivity")) for c in "RGB"}
    print(f"{'illuminant':20} {'material':8} {'X':>8} {'Y':>8} {'Z':>8}   {'x':>6} {'y':>6}   camera R,G,B (white-G=1)")
    for iname, E in illum.items():
        Xw, Yw, Zw = integrate_xyz(wl, cmf, E, lambda l: 1.0); k = 100.0 / Yw
        cw = {c: sum(E(l) * crv[c](l) for l in range(380, 781)) for c in "RGB"}
        for mname, R in mats.items():
            X, Y, Z = (v * k for v in integrate_xyz(wl, cmf, E, R))
            cr = [sum(E(l) * R(l) * crv[c](l) for l in range(380, 781)) / cw["G"] for c in "RGB"]
            print(f"{iname:20} {mname:8} {X:8.2f} {Y:8.2f} {Z:8.2f}   {X/(X+Y+Z):6.3f} {Y/(X+Y+Z):6.3f}   {cr[0]:.3f} {cr[1]:.3f} {cr[2]:.3f}")


if __name__ == "__main__":
    main()
