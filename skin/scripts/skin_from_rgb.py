#!/usr/bin/env python3
"""Skin albedo image -> biophysical parameter maps and a spectral reflectance EXR.

usage: skin_from_rgb.py INPUT OUTDIR --lightrt <lightrt>/examples/mtlxrender
                        [--camera physlight/usd/camera_X.usda] [--illuminant D65] [--mask MASK.png]
                        [--stack2exr <lightusd-assets>/spectral/.cache/stack2exr] [--chunk 8192]
INPUT: diffuse skin albedo (specular removed, e.g. cross-polarised), white-balanced so a perfect white is (1,1,1):
  *.npy  float H x W x 3, linear;   *.png / *.jpg  sRGB-encoded (decoded to linear).
Colour space: linear Rec.709 primaries seen by the CIE 1931 observer under the illuminant (default), or raw camera
RGB with --camera (spectral sensitivities from PhysLight). Pixels outside --mask (or with any channel <= 0) are skipped.
OUTDIR gets params.npz (melanin_column_um = melanin x epidermis_um, the identifiable epidermal quantity; melanin and
epidermis_um, which individually follow the prior, see reports/identifiability.md; blood, oxygenation, rgb_residual), one 8-bit preview PNG per map,
spectrum.f32 ([wavelength][y][x], 81 bands 380-780 nm) and, with --stack2exr, spectrum.exr (reflective, T.<nm>nm).
The spectrum reproduces the input RGB exactly (skin model plus the smoothest residual correction; skin_invert.py)."""
import argparse, json, pathlib, subprocess, sys, time
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import skin_invert as si, skin_colour as c

def read_rgb(path):
    p = pathlib.Path(path)
    if p.suffix == ".npy": return np.load(p).astype(np.float64)[..., :3]
    a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float64) / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)

def camera_from_usda(path):
    import re
    s = pathlib.Path(path).read_text(); S = []
    for body in re.findall(r"float2\[\] wavelength:sensitivity = \[([^\]]*)\]", s)[:3]:
        pts = np.array([[float(a), float(b)] for a, b in re.findall(r"\(([\d.]+), ([\d.eE+-]+)\)", body)])
        S.append(np.interp(si.NM, pts[:, 0], pts[:, 1], left=0, right=0))
    return np.stack(S, 1)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input"); ap.add_argument("outdir"); ap.add_argument("--lightrt", required=True)
    ap.add_argument("--camera"); ap.add_argument("--illuminant", default="D65"); ap.add_argument("--mask")
    ap.add_argument("--stack2exr"); ap.add_argument("--chunk", type=int, default=8192)
    a = ap.parse_args()
    cmf, ill = c.load(a.lightrt)
    S = camera_from_usda(a.camera) if a.camera else si.srgb_observer(cmf)
    inv = si.Inverter(si.Skin(), si.Camera(S, ill[a.illuminant]), si.load_prior())
    img = read_rgb(a.input); H, W, _ = img.shape
    ok = (img > 0).all(-1)
    if a.mask: ok &= np.asarray(Image.open(a.mask).convert("L")) > 127
    px = img[ok]; Q = np.zeros((len(px), 4)); SP = np.zeros((len(px), len(si.NM))); RES = np.zeros(len(px))
    t0 = time.time()
    for i in range(0, len(px), a.chunk):
        q, spec, spec_x = si.invert_exact(inv, px[i:i + a.chunk])
        Q[i:i + a.chunk], SP[i:i + a.chunk] = q, spec_x
        RES[i:i + a.chunk] = np.sqrt(((inv.cam.rgb(spec) - px[i:i + a.chunk]) ** 2).mean(1))
    dt = time.time() - t0
    out = pathlib.Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
    maps = {}
    for k, name in enumerate(("melanin", "epidermis_um", "blood", "oxygenation")):
        m = np.full((H, W), np.nan); m[ok] = Q[:, k]; maps[name] = m
        lo, hi = si.LO[k], si.HI[k]
        Image.fromarray((np.nan_to_num((m - lo) / (hi - lo)) * 255).clip(0, 255).astype(np.uint8)).save(out / f"{name}.png")
    maps["melanin_column_um"] = maps["melanin"] * maps["epidermis_um"]
    r = np.full((H, W), np.nan); r[ok] = RES; maps["rgb_residual"] = r
    np.savez_compressed(out / "params.npz", **maps)
    cube = np.zeros((len(si.NM), H, W), np.float32); cube[:, ok] = SP.T.astype(np.float32)
    cube.tofile(out / "spectrum.f32")
    if a.stack2exr:
        subprocess.run([a.stack2exr, str(out / "spectrum.f32"), str(W), str(H), str(len(si.NM)), "380", "5",
                        str(out / "spectrum.exr"), "reflective"], check=True)
    json.dump({"pixels": int(ok.sum()), "seconds": dt, "space": a.camera or "CIE observer, linear Rec.709",
               "illuminant": a.illuminant, "median_rgb_residual_before_correction": float(np.median(RES)) if len(RES) else None},
              open(out / "summary.json", "w"), indent=1)
    print(f"{int(ok.sum())} pixels in {dt:.1f} s ({dt / max(1, ok.sum()) * 1e6:.0f} us per pixel); wrote {out}")

if __name__ == "__main__": main()
