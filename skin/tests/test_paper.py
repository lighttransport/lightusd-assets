from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import skin_optics as o


def test_minor_extinction():
    w = np.array([420., 450., 500.])
    params = (0.05, 0.90, 0.02, 0.75)
    old = o.layers_paper2(w, *params, legacy=True)
    new = o.layers_paper2(w, *params)
    bc = np.interp(w, *o._BC) / 536.8726
    bil = np.interp(w, *o._BIL) / 584.66
    delta = np.log(10.) - 1
    np.testing.assert_allclose(new[0] - old[0], delta * .95 * .00021 * bc)
    np.testing.assert_allclose(new[2] - old[2], delta * .02 * (.05 * bil + .00007 * bc))
    for i in (1, 3):
        np.testing.assert_array_equal(new[i], old[i])


@pytest.mark.parametrize("legacy", [False, True])
def test_flat_archive(tmp_path, legacy):
    if not (ROOT / "mc/skin_mc2d").exists():
        pytest.skip("build mc/skin_mc2d first")
    path = tmp_path / "flat.npz"
    cmd = [sys.executable, "-I", str(ROOT / "scripts/sweep_paper.py"), "--faithful",
           "--points", "2", "--photons", "10", "--threads", "1", "--out", str(path)]
    subprocess.run(cmd + (["--legacy"] if legacy else []), check=True)
    with np.load(path) as d:
        assert bool(d["legacy"]) == legacy
        assert not {"Rn", "Rl", "rbar"}.intersection(d.files)
        assert d["diffuse"].shape == (2, 21)
        assert np.all((d["diffuse"] >= 0) & (d["diffuse"] <= 1))
