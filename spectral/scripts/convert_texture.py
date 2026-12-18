#!/usr/bin/env python3
"""Multispectral image stacks -> spectral EXR (+ USD stub). Stdlib only.

  convert_texture.py cave <scene_dir> <out_dir> [wl0=400] [step=10]
      Columbia CAVE: a folder of per-band 16-bit greyscale PNGs (name_01.png .. name_31.png, 400-700 nm at 10 nm).
      Values are scaled by 1/65535 into reflectance-like units: CAVE data is radiance under its own illuminant and is NOT
      a calibrated reflectance (see the dataset notes); the EXR is labelled emissive for that reason.
  convert_texture.py raw <cube.f32> <W> <H> <N> <wl0> <step> <out_dir>
      raw float32 [wavelength][y][x] (use for SpecTex/ENVI cubes after export).

Outputs exceed the lightusd-assets 5 MB per asset limit for full images; keep them out of Git.
"""
import array, glob, os, re, struct, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import write_raw, to_exr, usd_stub


def read_png16(path):
    d = open(path, "rb").read()
    assert d[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat, W = 8, b"", None
    while pos < len(d):
        n, t = struct.unpack(">I4s", d[pos:pos + 8]); body = d[pos + 8:pos + 8 + n]; pos += 12 + n
        if t == b"IHDR": W, H, depth, ctype = struct.unpack(">IIBB", body[:10]); interlace = body[12]
        elif t == b"IDAT": idat += body
    if ctype != 0 or depth not in (8, 16) or interlace: raise SystemExit(f"{path}: only non-interlaced greyscale 8/16-bit PNG supported")
    bpp = depth // 8; stride = W * bpp
    raw = zlib.decompress(idat); out = bytearray(H * stride); prev = bytearray(stride)
    for y in range(H):
        f = raw[y * (stride + 1)]; line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0; b = prev[i]; c = prev[i - bpp] if i >= bpp else 0
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + ((a + b) >> 1)) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out[y * stride:(y + 1) * stride] = line; prev = line
    vals = struct.unpack(f">{W*H}H", out) if depth == 16 else tuple(out)
    return W, H, [v / (65535.0 if depth == 16 else 255.0) for v in vals]


def main(a):
    if a[0] == "cave":
        files = sorted(glob.glob(os.path.join(a[1], "*.png")), key=lambda p: int(re.findall(r"(\d+)\.png$", p)[0]))
        out = a[2]; wl0 = float(a[3]) if len(a) > 3 else 400.0; step = float(a[4]) if len(a) > 4 else 10.0
        os.makedirs(out, exist_ok=True); name = os.path.basename(os.path.normpath(a[1]))
        planes = []; 
        for p in files:
            W, H, v = read_png16(p); planes.append(v)
        raw = os.path.join(out, name + ".f32"); write_raw(raw, planes); N = len(planes)
    else:
        raw, W, H, N, wl0, step, out = a[1], int(a[2]), int(a[3]), int(a[4]), float(a[5]), float(a[6]), a[7]
        os.makedirs(out, exist_ok=True); name = os.path.splitext(os.path.basename(raw))[0]
    exr = os.path.join(out, name + ".exr")
    to_exr(raw, W, H, N, wl0, step, exr, fourier=False)
    usd_stub(os.path.join(out, name + ".usda"), name, exr, wl0, step, N, "emission", '        string note = "image radiance; not a calibrated reflectance"\n')

if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    main(sys.argv[1:])
