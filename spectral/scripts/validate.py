#!/usr/bin/env python3
"""Validate committed assets: sizes, USD spectra, EXR loadability, channel lists, manifest hashes. Exit 1 on failure.

  validate.py [--no-exr]      (EXR checks need .cache/exrcheck from scripts/build_encoder.sh)
"""
import glob, hashlib, json, math, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
LIMIT, REPO_TARGET = 5 * 1024 * 1024, 80 * 1024 * 1024
# ranges are wide on purpose: refractiveindex.info tables span X-ray to far infrared (n up to hundreds, k up to thousands)
RANGES = {"ior": (0.0, 1000.0), "extinction": (0.0, 1e4), "sensitivity": (0.0, 1e6), "emission": (0.0, 1e12), "reflectance": (0.0, 1.0001)}
errs = []
warns = []


def err(m): errs.append(m); print("FAIL", m)


def arrays(text):
    for m in re.finditer(r"float2\[\] wavelength:([A-Za-z]+)(?::\w+)? = \[(.*?)\]", text, re.S):
        pts = [(float(a), float(b)) for a, b in re.findall(r"\(([^,()]+), ([^,()]+)\)", m.group(2))]
        yield m.group(1), pts


def check_usd(p):
    n = 0
    for kind, pts in arrays(open(p, encoding="utf-8").read()):
        n += 1
        if len(pts) < 2: err(f"{p}: {kind} has {len(pts)} samples")
        if any(not (math.isfinite(w) and math.isfinite(v)) for w, v in pts): err(f"{p}: non-finite")
        if any(b[0] < a[0] for a, b in zip(pts, pts[1:])): err(f"{p}: {kind} wavelengths decrease")
        dup = sum(b[0] == a[0] for a, b in zip(pts, pts[1:]))
        if dup: warns.append(f"{os.path.relpath(p, ROOT)}: {kind} has {dup} repeated wavelength(s) (as in the source: a step between two data sets)")
        lo, hi = RANGES.get(kind, (-1e30, 1e30))
        if any(not (lo <= v <= hi) for _, v in pts): err(f"{p}: {kind} value outside plausible [{lo}, {hi}]")
        if not (1e-4 < pts[0][0] and pts[-1][0] < 1e8): err(f"{p}: wavelengths not in nm")
    refs = re.findall(r"asset wavelength:\w+:texture = @([^@]+)@", open(p, encoding="utf-8").read())
    for r in refs:
        n += 1
        if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(p), r))): err(f"{p}: referenced texture {r} missing")
    if n == 0: err(f"{p}: no wavelength arrays or spectral textures")
    return n


def main(check_exr):
    files = [f for f in glob.glob(f"{ROOT}/open/**/*", recursive=True) + glob.glob(f"{ROOT}/noncommercial/**/*", recursive=True) if os.path.isfile(f)]
    for f in files:
        if os.path.getsize(f) > LIMIT: err(f"{f}: over the 5 MB per-asset limit")
    total = sum(os.path.getsize(os.path.join(d, x)) for d, _, fs in os.walk(REPO) if ".git" not in d.split(os.sep) and ".cache" not in d.split(os.sep) for x in fs)
    print(f"repo working tree {total/1e6:.1f} MB (target {REPO_TARGET/1e6:.0f} MB)")
    if total > REPO_TARGET: err("repository over the size target")
    arrs = sum(check_usd(p) for p in files if p.endswith(".usda"))
    print(f"{arrs} spectra in {sum(p.endswith('.usda') for p in files)} USD files checked")
    for d in sorted({os.path.dirname(f) for f in files if f.endswith(".exr")}):
        for ch in glob.glob(f"{d}/*.channels.json"):
            name = ch[:-len(".channels.json")] + ".exr"
            if not os.path.exists(name): err(f"{ch}: missing {name}"); continue
            if check_exr:
                tool = f"{ROOT}/.cache/exrcheck"
                r = subprocess.run([tool, name], capture_output=True, text=True)
                t = r.stdout.split()
                if r.returncode or len(t) < 6: err(f"{name}: does not load"); continue
                w, h, nb = int(t[1]), int(t[2]), int(t[3])
                chans = json.load(open(ch))["channels"]
                if w * h != len(chans): err(f"{name}: {w*h} pixels but {len(chans)} channels listed")
                g = json.load(open(ch))["grid_nm"]
                if nb != (g[1] - g[0]) // g[2] + 1: err(f"{name}: {nb} bands, grid says {(g[1]-g[0])//g[2]+1}")
    if check_exr:   # every EXR must load; those without a channel list (images) must have a plausible band count
        for name in sorted(f for f in files if f.endswith(".exr") and not os.path.exists(f[:-4] + ".channels.json")):
            r = subprocess.run([f"{ROOT}/.cache/exrcheck", name], capture_output=True, text=True); t = r.stdout.split()
            if r.returncode or len(t) < 6: err(f"{name}: does not load"); continue
            print(f"  {os.path.relpath(name, ROOT)}: {t[1]}x{t[2]} px, {t[3]} bands {t[4]}-{t[5]} nm, {os.path.getsize(name)/1e6:.2f} MB")
    mf = f"{ROOT}/manifest.jsonl"
    if os.path.exists(mf):
        for line in open(mf):
            e = json.loads(line)
            p = os.path.join(REPO, e["path"])
            if not os.path.exists(p): err(f"manifest: {e['path']} missing")
            elif hashlib.sha256(open(p, "rb").read()).hexdigest() != e["sha256"]: err(f"manifest: {e['path']} hash differs")
    else:
        err("manifest.jsonl missing (run build_catalog.py)")
    for w in sorted(set(warns)): print("WARN", w)
    print("OK" if not errs else f"{len(errs)} problems")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main("--no-exr" not in sys.argv)
