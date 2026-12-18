#!/usr/bin/env python3
"""Write an sRGB PNG preview of a hyperspectral spectral EXR (decode -> CIE 1931 XYZ -> linear sRGB -> tone map).

usage: preview_hdri.py in.exr out.png [--exposure auto|<stops>] [--tonemap reinhard|clip] [--max-width N]
Needs numpy and .cache/exrcheck (scripts/build_encoder.sh). The preview is for eyeballing only: wavelengths outside the
EXR's band range contribute nothing, so saturated blues/reds are slightly dim; no chromatic adaptation is applied
(XYZ is taken as D65-referred sRGB primaries). PNG is written with zlib only (no Pillow).
"""
import csv, os, struct, subprocess, sys, tempfile, zlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CMF = os.path.join(os.path.dirname(ROOT), "physlight/src/docs/tex/figures_src/data/cie/CIE_xyz_1931_2deg.csv")
M = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])


def decode(exr):
    chk = os.path.join(ROOT, ".cache", "exrcheck")
    with tempfile.TemporaryDirectory() as d:
        raw = os.path.join(d, "x.f32")
        out = subprocess.run([chk, "--dump", raw, exr], check=True, capture_output=True, text=True).stdout.split()
        w, h, n, wl0, wl1 = int(out[1]), int(out[2]), int(out[3]), float(out[4]), float(out[5])
        cube = np.fromfile(raw, dtype="<f4").reshape(n, h, w)
    return cube, np.linspace(wl0, wl1, n)


def to_srgb_linear(cube, wl):
    rows = [[float(x) for x in r] for r in csv.reader(open(CMF)) if r]
    c = np.array(rows)
    cmf = np.stack([np.interp(wl, c[:, 0], c[:, k]) for k in (1, 2, 3)], axis=1)   # (n, 3)
    dl = (wl[-1] - wl[0]) / max(len(wl) - 1, 1)
    xyz = np.tensordot(cube.astype(np.float64), cmf, axes=([0], [0])) * dl         # (h, w, 3)
    return np.maximum(xyz @ M.T, 0.0), xyz


def encode(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


def write_png(path, rgb8):
    h, w, _ = rgb8.shape
    raw = b"".join(b"\x00" + rgb8[y].tobytes() for y in range(h))
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
                chunk(b"tEXt", b"Software\x00preview_hdri.py (spectral -> XYZ -> sRGB, not colour-managed)") +
                chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main(argv):
    if len(argv) < 3: print(__doc__); return 2
    exr, png = argv[1], argv[2]
    opt = {argv[i]: argv[i + 1] for i in range(3, len(argv) - 1, 2)}
    cube, wl = decode(exr)
    lin, xyz = to_srgb_linear(cube, wl)
    exp = opt.get("--exposure", "auto")
    Y = xyz[..., 1]
    if exp == "auto":      # map the 90th-percentile luminance to 0.5 (after tone map: ~mid grey)
        p = float(np.percentile(Y, 90)); scale = 1.0 / max(p, 1e-12)
    else:
        scale = 2.0 ** float(exp)
    lin = lin * scale
    if opt.get("--tonemap", "reinhard") == "reinhard":
        L = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
        lin = lin * (1.0 / (1.0 + L))[..., None] * 1.0
    rgb = encode(lin)
    mw = int(opt.get("--max-width", 0))
    if mw and rgb.shape[1] > mw:
        k = int(np.ceil(rgb.shape[1] / mw)); h2, w2 = rgb.shape[0] // k, rgb.shape[1] // k
        rgb = rgb[:h2 * k, :w2 * k].reshape(h2, k, w2, k, 3).mean(axis=(1, 3))
    write_png(png, (rgb * 255 + 0.5).astype(np.uint8))
    print(f"{png}: {rgb.shape[1]}x{rgb.shape[0]}, bands {len(wl)} {wl[0]:g}-{wl[-1]:g} nm, p90 luminance {np.percentile(Y, 90):.4g}, peak {Y.max():.4g}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
