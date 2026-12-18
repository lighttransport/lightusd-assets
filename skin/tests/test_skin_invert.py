"""Round trip of the RGB inversion on a synthetic skin image with known parameter maps.
run: .venv/bin/python -m pytest -q tests   (needs LIGHTRT_MTLXRENDER=<lightrt>/examples/mtlxrender)"""
import os, pathlib, subprocess, sys, tempfile
import numpy as np
H = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(H / "scripts"))
import skin_invert as si, skin_colour as c

def synthetic(n=48):
    y, x = np.mgrid[0:n, 0:n] / (n - 1)
    q = np.stack([0.004 + 0.25 * x ** 2, 40 + 60 * y, 0.006 + 0.05 * np.exp(-((x - .6) ** 2 + (y - .4) ** 2) / .04),
                  0.6 + 0.35 * y], -1)
    return q

def test_round_trip():
    mr = os.environ.get("LIGHTRT_MTLXRENDER")
    if not mr: import pytest; pytest.skip("set LIGHTRT_MTLXRENDER")
    cmf, ill = c.load(mr)
    cam = si.Camera(si.srgb_observer(cmf), ill["D65"]); skin = si.Skin()
    q = synthetic(); rgb = cam.rgb(skin.spectrum(q.reshape(-1, 4))).reshape(q.shape[:2] + (3,))
    with tempfile.TemporaryDirectory() as d:
        np.save(f"{d}/in.npy", rgb)
        subprocess.run([sys.executable, str(H / "scripts" / "skin_from_rgb.py"), f"{d}/in.npy", f"{d}/out", "--lightrt", mr], check=True)
        p = np.load(f"{d}/out/params.npz")
        cube = np.fromfile(f"{d}/out/spectrum.f32", np.float32).reshape(len(si.NM), *rgb.shape[:2])
    back = cam.rgb(cube.reshape(len(si.NM), -1).T.astype(np.float64)).reshape(rgb.shape)
    assert np.abs(back - rgb).max() < 1e-4                        # the spectrum reproduces the input RGB
    assert np.corrcoef(p["melanin"].ravel(), q[..., 0].ravel())[0, 1] > 0.9
    assert np.corrcoef(p["blood"].ravel(), q[..., 2].ravel())[0, 1] > 0.7
