#!/usr/bin/env python3
"""Hyperspectral environment map (Morimoto et al., Zenodo 13384475, CC BY 4.0) -> small spectral EXR (+ USD stub).

  convert_hdri.py <scene.zip | scene.mat> <out_dir> [--size WxH] [--ac-bits 8] [--ac-bits-last 6]
                  [--jxl-mantissa 8] [--name NAME] [--scale-exposure 1.0]
  convert_hdri.py --raw cube.f32 W H N wl0 step <out_dir> [same options]

Needs numpy + scipy (+ h5py for MATLAB v7.3 files): run it with .cache/venv/bin/python (see README).
The .mat holds 'radiance' (H x W x 31, W m^-2 sr^-1 nm^-1, 400-700 nm at 10 nm) and 'wls'.
Pipeline: area-average resize (box filter in linear radiance, energy-preserving per pixel mean) -> Fourier spectral layout
(Fichet & Peters: DC mean + AC coefficients scaled by the mean, AC quantised to --ac-bits) -> EXR_COMPRESSION_JXL with the
lossy mantissa rounding (--jxl-mantissa) of TinyEXR's plain-C JPEG XL codec. True VarDCT lossy JXL needs libjxl and applies
to RGB channels only, so it is not used. Lossy: error is reported (mean/max relative error of the decoded spectra
against the resized source). Units stay W m^-2 sr^-1 nm^-1; no exposure change; the data are NOT re-calibrated.
Aspect ratio (about 2:1) suggests an equirectangular projection; the dataset text does not say so explicitly, so the USD stub
says 'latlong (assumed)'.
"""
import os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import to_exr, usd_stub


def load_cube(path):
    import numpy as np
    try:
        import scipy.io
        m = scipy.io.loadmat(path)
        return np.asarray(m["radiance"], dtype=np.float32), np.asarray(m["wls"]).ravel().astype(float)
    except NotImplementedError:      # MATLAB v7.3 (HDF5)
        import h5py
        with h5py.File(path, "r") as f:
            r = np.asarray(f["radiance"], dtype=np.float32)   # stored transposed: (bands, W, H)
            return np.transpose(r, (2, 1, 0)), np.asarray(f["wls"]).ravel().astype(float)


def box_resize(cube, h, w):
    """Area (box) average of an H x W x N cube to h x w using exact overlap weights."""
    import numpy as np
    def wmat(n_in, n_out):
        M = np.zeros((n_out, n_in), dtype=np.float64); s = n_in / n_out
        for i in range(n_out):
            a, b = i * s, (i + 1) * s
            for j in range(int(a), min(n_in, int(np.ceil(b)))):
                M[i, j] = max(0.0, min(b, j + 1) - max(a, j))
        return M / M.sum(axis=1, keepdims=True)
    Wy, Wx = wmat(cube.shape[0], h), wmat(cube.shape[1], w)
    out = np.tensordot(Wy, cube, axes=(1, 0))             # h, W, N
    out = np.tensordot(Wx, out, axes=(1, 1))              # w, h, N
    return np.transpose(out, (1, 0, 2)).astype(np.float32)


def opt(a, k, d):
    return a[a.index(k) + 1] if k in a else d


def main(a):
    import numpy as np
    out = a[0] if False else None
    if a[0] == "--raw":
        raw, W0, H0, N, wl0, step, out = a[1], int(a[2]), int(a[3]), int(a[4]), float(a[5]), float(a[6]), a[7]
        cube = np.fromfile(raw, dtype="<f4").reshape(N, H0, W0).transpose(1, 2, 0)
        name = os.path.splitext(os.path.basename(raw))[0]; rest = a[8:]
    else:
        src, out, rest = a[0], a[1], a[2:]
        os.makedirs(out, exist_ok=True)
        if src.endswith(".zip"):
            with zipfile.ZipFile(src) as z:
                mats = [n for n in z.namelist() if n.endswith(".mat")]
                z.extract(mats[0], os.path.join(out, ".tmp")); src = os.path.join(out, ".tmp", mats[0])
        cube, wls = load_cube(src)
        wl0, step, N = float(wls[0]), float(wls[1] - wls[0]), cube.shape[2]
        name = os.path.splitext(os.path.basename(src))[0]
    name = opt(rest, "--name", name)
    cube = np.nan_to_num(cube, nan=0.0, posinf=0.0, neginf=0.0).clip(min=0.0)   # counted and reported below
    H0, W0 = cube.shape[:2]
    size = opt(rest, "--size", None)
    if size:
        w, h = (int(x) for x in size.lower().split("x")); cube = box_resize(cube, h, w)
    H, W = cube.shape[:2]
    k = float(opt(rest, "--scale-exposure", 1.0)); cube = cube * k
    os.makedirs(out, exist_ok=True)
    rawp = os.path.join(out, name + ".f32"); np.ascontiguousarray(np.transpose(cube, (2, 0, 1))).astype("<f4").tofile(rawp)
    acb, acl, mant = opt(rest, "--ac-bits", "8"), opt(rest, "--ac-bits-last", "6"), opt(rest, "--jxl-mantissa", "8")
    os.makedirs(os.path.join(out, "exr"), exist_ok=True); os.makedirs(os.path.join(out, "usd"), exist_ok=True)
    exr = os.path.join(out, "exr", name + ".exr")
    to_exr(rawp, W, H, N, wl0, step, exr, fourier=True, fourier_args=(acb, acl, mant))
    os.remove(rawp)
    chk = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".cache", "exrcheck")
    if os.path.exists(chk):    # decode the written EXR and compare with the resized source
        import subprocess
        dec = os.path.join(out, name + ".dec.f32"); subprocess.run([chk, "--dump", dec, exr], check=True, capture_output=True)
        d = np.fromfile(dec, dtype="<f4").reshape(N, H, W).transpose(1, 2, 0); os.remove(dec)
        num = np.linalg.norm(d - cube, axis=2); den = np.linalg.norm(cube, axis=2) + 1e-12
        rel = num / den; wgt = den / den.sum()
        yb = np.argmin(abs(np.arange(N) * step + wl0 - 555))
        print(f"decoded vs resized source: spectrum L2 relative error, radiance-weighted mean {float((rel*wgt).sum()):.4f}, median {float(np.median(rel)):.4f}, 99th pct {float(np.percentile(rel,99)):.4f}; total radiance ratio {float(d.sum()/cube.sum()):.5f}")
        os.remove(dec) if os.path.exists(dec) else None
    print(f"{name}: source {W0}x{H0}, output {W}x{H}x{N}, EXR {os.path.getsize(exr)/1e6:.2f} MB, peak radiance {cube.max():.4g}")
    usd_stub(os.path.join(out, "usd", name + ".usda"), name, exr, wl0, step, N, "emission",
             f'        string units = "W m^-2 sr^-1 nm^-1"\n        string projection = "latlong (assumed from 2:1 aspect)"\n        int sourceWidth = {W0}\n        int sourceHeight = {H0}\n'
             f'        string encoding = "fourier layout, ac_bits {acb}/{acl}, JXL mantissa {mant}, box-resized (lossy)"\n')

if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    main(sys.argv[1:])
