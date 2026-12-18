import csv, math, os, subprocess, sys, tempfile, unittest, hashlib, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts")); sys.path.insert(0, os.path.join(ROOT, "examples", "python"))
import normalize, validate
from integrate import load_cmf, integrate_xyz, flat_grid


class Resampling(unittest.TestCase):
    def test_linear_inside_none_outside(self):
        self.assertAlmostEqual(normalize.interp([400, 500], [1.0, 3.0], 450), 2.0)
        self.assertIsNone(normalize.interp([400, 500], [1.0, 3.0], 390))
        self.assertIsNone(normalize.interp([400, 500], [1.0, 3.0], 510))

    def test_flush_counts(self):
        normalize.FLUSHED[0] = 0
        s = normalize.usd_f2([400, 410], [1e-239, 0.5])
        self.assertIn("(400, 0)", s); self.assertEqual(normalize.FLUSHED[0], 1)


class Analytic(unittest.TestCase):
    def test_flat_reflectance_equal_energy(self):
        wl, xyz = load_cmf()
        E = lambda l: 1.0
        X, Y, Z = integrate_xyz(wl, xyz, E, lambda l: 0.5)
        # integral of ybar over 360-830 nm of the CIE 1931 table is 106.857 (equal-energy, 1 nm); reflectance 0.5 halves it
        self.assertAlmostEqual(Y / 0.5, 106.857, delta=0.05)
        self.assertAlmostEqual(X / Y, 1.0, delta=0.01); self.assertAlmostEqual(Z / Y, 1.0, delta=0.01)  # equal-energy white: X=Y=Z

    def test_normal_incidence_fresnel(self):
        n, k = 1.5, 0.0
        self.assertAlmostEqual(((n - 1) ** 2 + k * k) / ((n + 1) ** 2 + k * k), 0.04)


class Assets(unittest.TestCase):
    def test_usd_arrays_valid(self):
        import glob
        for p in glob.glob(f"{ROOT}/open/**/*.usda", recursive=True) + glob.glob(f"{ROOT}/noncommercial/**/*.usda", recursive=True):
            validate.errs.clear(); self.assertGreater(validate.check_usd(p), 0, p); self.assertEqual(validate.errs, [], p)

    def test_provenance_files_present(self):
        for d in ("open/refractiveindex", "noncommercial/jiang-camspec"):
            self.assertTrue(os.path.exists(f"{ROOT}/{d}/PROVENANCE.md"), d)

    def test_sources_have_licence_and_status(self):
        for s in json.load(open(f"{ROOT}/config/sources.json"))["sources"]:
            for k in ("id", "status", "data_license", "url", "reason", "measured_or_inferred"):
                self.assertIn(k, s)
            self.assertNotEqual(s["status"], "")

    def test_noncommercial_separate(self):
        for s in json.load(open(f"{ROOT}/config/sources.json"))["sources"]:
            if s.get("bundle") == "noncommercial": self.assertTrue(os.path.isdir(f"{ROOT}/noncommercial/{s['id']}"))
            if "NC" in s["data_license"]: self.assertNotEqual(s.get("bundle"), "open")


class Converters(unittest.TestCase):
    def test_synthetic_brdf_roundtrip(self):
        exe = os.path.join(ROOT, ".cache", "exrcheck")
        if not (os.path.exists(exe) and os.path.exists(os.path.join(ROOT, ".cache", "stack2exr"))): self.skipTest("tools not built")
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, f"{ROOT}/scripts/convert_brdf.py", "synthetic", d], check=True, capture_output=True)
            out = subprocess.run([exe, f"{d}/lambertian_synthetic_ti0.exr"], capture_output=True, text=True).stdout.split()
            self.assertEqual(out[1:4], ["32", "16", "31"])

    def test_png16_reader(self):
        import struct, zlib
        sys.path.insert(0, os.path.join(ROOT, "scripts")); import convert_texture
        W, H = 3, 2; vals = [0, 1000, 65535, 20000, 30000, 40000]
        raw = b"".join(b"\x00" + struct.pack(">3H", *vals[y * W:(y + 1) * W]) for y in range(H))
        def chunk(t, b): return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 16, 0, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f: f.write(png)
        w, h, v = convert_texture.read_png16(f.name); os.unlink(f.name)
        self.assertEqual((w, h), (W, H)); self.assertAlmostEqual(v[2], 1.0); self.assertAlmostEqual(v[1], 1000 / 65535)


if __name__ == "__main__":
    unittest.main()
