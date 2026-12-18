"""Shared helpers for the large-dataset converters (stdlib; numpy optional)."""
import array, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STACK2EXR = os.path.join(os.path.dirname(HERE), ".cache", "stack2exr")


def write_raw(path, planes):
    """planes: iterable of float sequences, one per wavelength ([y*W+x]); writes little-endian float32."""
    with open(path, "wb") as f:
        for p in planes:
            a = array.array("f", p)
            if sys.byteorder == "big":
                a.byteswap()
            a.tofile(f)


def to_exr(raw, W, H, N, wl0, step, out, fourier=True, fourier_args=()):
    if not os.path.exists(STACK2EXR):
        raise SystemExit("build the tools first: LIGHTRT_ROOT=... TINYEXR_ROOT=... scripts/build_encoder.sh")
    cmd = [STACK2EXR, raw, str(W), str(H), str(N), str(wl0), str(step), out] + ((["fourier"] + [str(x) for x in fourier_args]) if fourier else [])
    subprocess.run(cmd, check=True)
    print(f"{out}: {os.path.getsize(out)/1e6:.2f} MB")


def usd_stub(path, name, exr, wl0, step, n, kind, extra=""):
    """Small USD prim pointing at the spectral EXR; the attribute names are LightUSD's proposed (not standard USD)."""
    with open(path, "w", encoding="utf-8") as f:
        f.write('#usda 1.0\n(\n    unitForWavelength = "nanometers"\n)\n\n')
        f.write(f'def Scope "{name}" (\n    customData = {{\n        string kind = "{kind}"\n        double wavelengthStart = {wl0}\n        double wavelengthStep = {step}\n        int bands = {n}\n{extra}    }}\n)\n{{\n')
        f.write(f'    asset wavelength:{ "emission" if kind != "reflectance" else "reflectance" }:texture = @../exr/{os.path.basename(exr)}@\n}}\n')
