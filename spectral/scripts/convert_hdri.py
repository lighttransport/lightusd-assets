#!/usr/bin/env python3
"""Hyperspectral environment map (Morimoto et al., Zenodo 13384475, CC BY 4.0) -> spectral EXR + USD stub.

  convert_hdri.py indoor_scene1.mat out_dir            needs numpy + scipy (scipy.io.loadmat; MATLAB v5 files)
  convert_hdri.py --raw cube.f32 W H N wl0 step out_dir      from a raw float32 [wavelength][y][x] cube (no scipy)

The .mat holds 'radiance' (H x W x bands, W m^-2 sr^-1 nm^-1, 400-700 nm at 10 nm) and 'wls'. The EXR keeps
the source radiometric units, uses the Fourier/HTJ2K layout (about 10x smaller than raw bands) and is NOT
re-calibrated; the source documents no absolute exposure beyond the stated radiance units. A 1019 x 2035 x 31 cube
is ~250 MB raw, so keep outputs out of Git (they exceed the 5 MB per asset limit of lightusd-assets).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import write_raw, to_exr, usd_stub

def main(a):
    if a and a[0] == "--raw":
        raw, W, H, N, wl0, step, out = a[1], int(a[2]), int(a[3]), int(a[4]), float(a[5]), float(a[6]), a[7]
        name = os.path.splitext(os.path.basename(raw))[0]
    else:
        import numpy as np, scipy.io
        m = scipy.io.loadmat(a[0]); cube = np.asarray(m["radiance"], dtype="<f4"); wls = np.asarray(m["wls"]).ravel()
        H, W, N = cube.shape; wl0, step = float(wls[0]), float(wls[1] - wls[0]); out = a[1]
        os.makedirs(out, exist_ok=True)
        name = os.path.splitext(os.path.basename(a[0]))[0]
        raw = os.path.join(out, name + ".f32"); np.moveaxis(cube, 2, 0).tofile(raw)
    os.makedirs(out, exist_ok=True)
    exr = os.path.join(out, name + ".exr")
    to_exr(raw, W, H, N, wl0, step, exr, fourier=True)
    usd_stub(os.path.join(out, name + ".usda"), name, exr, wl0, step, N, "emission",
             '        string units = "W m^-2 sr^-1 nm^-1"\n        string projection = "latlong (as in source)"\n')

if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    main(sys.argv[1:])
