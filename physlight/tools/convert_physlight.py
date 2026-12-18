#!/usr/bin/env python3
"""Convert PhysLight spectral data (fork of wetadigital/physlight) to USD and spectral EXR.

usage: convert_physlight.py <physlight checkout> <physlight_encode binary> <out dir>

Writes <out>/usd/*.usda, <out>/exr/*.exr, <out>/ENCODING.md. Stdlib only. The encoder binary
(tools/physlight_encode.c) applies the EXT-004 forms: cosine-8 if its max absolute error on the
peak-normalised spectrum is within TOL, else an adaptive knot curve (linear/held/Hermite).
"""
import csv, glob, json, os, re, subprocess, sys, tempfile

TOL = 0.01
SRC = sys.argv[1]; ENC = sys.argv[2]; OUT = sys.argv[3]


def ident(s):
    s = re.sub(r"[^A-Za-z0-9_]", "_", s.strip())
    return ("_" + s) if s[0].isdigit() else s


def encode(name, scale, refl, labels, wl, rows, exr_path):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(f"{ident(name)} {scale!r} {refl} {len(rows)} {len(wl)}\n")
        f.write(" ".join(repr(w) for w in wl) + "\n")
        for l, r in zip(labels, rows):
            f.write(ident(l) + " " + " ".join(repr(v) for v in r) + "\n")
    out = subprocess.run([ENC, f.name, exr_path, str(TOL)], check=True, capture_output=True, text=True).stdout
    os.unlink(f.name)
    res = []
    for line in out.strip().splitlines():
        t = line.split()
        res.append(dict(form=t[1], knots=int(t[2]), err8=float(t[3]), err=float(t[4]), s8=[float(x) for x in t[5:13]]))
    return res


def usd_float2(wl, vals):
    return "[" + ", ".join(f"({w:g}, {v:.9g})" for w, v in zip(wl, vals)) + "]"


def write_usd(path, dataset, attr, prov, labels, wl, rows, results, scale, lic):
    with open(path, "w", encoding="utf-8") as f:
        f.write('#usda 1.0\n(\n    doc = "PhysLight spectral data converted for LightUSD (EXT-004 spectral attributes)."\n')
        f.write('    unitForWavelength = "nanometers"\n)\n\n')
        f.write(f'def Scope "{ident(dataset)}" (\n    customData = {{\n')
        for k, v in prov.items():
            f.write(f'        string {k} = {json.dumps(v, ensure_ascii=False)}\n')
        f.write(f'        string license = {json.dumps(lic, ensure_ascii=False)}\n        double normalizationScale = {scale!r}\n    }}\n)\n{{\n')
        for l, r, e in zip(labels, rows, results):
            f.write(f'    def Scope "{ident(l)}" (\n        doc = {json.dumps(l, ensure_ascii=False)}\n    )\n    {{\n')
            f.write(f'        float2[] {attr} = {usd_float2(wl, r)} (\n')
            f.write(f'            spectralTolerance = {TOL}\n            spectralEncoding = "auto"\n')
            f.write(f'            customData = {{ string chosenForm = "{e["form"]}"; int knots = {e["knots"]}; double maxAbsError = {e["err"]} }}\n        )\n')
            f.write('    }\n')
        f.write('}\n')


def main():
    os.makedirs(f"{OUT}/usd", exist_ok=True); os.makedirs(f"{OUT}/exr", exist_ok=True)
    table = []
    wd = "wetadigital/physlight (Wētā Digital, now Wētā FX), fork lighttransport/physlight"

    # --- cameras (JSON, 380-780 @ 5 nm, R/G/B) ---
    for p in sorted(glob.glob(f"{SRC}/data/camera/*.json")):
        j = json.load(open(p)); h = j["header"]
        d = j["spectral_data"]["data"]["main"]
        wl = sorted(float(k) for k in d)
        rows = [[d[str(int(w))][c] for w in wl] for c in range(3)]
        scale = max(max(r) for r in rows)
        name = os.path.basename(p).replace("_380_780_5.json", "")
        res = encode(name, scale, 0, ["R", "G", "B"], wl, rows, f"{OUT}/exr/camera_{name}.exr")
        prov = dict(source="data/camera/" + os.path.basename(p), creator=h.get("document_creator", ""),
                    origin=wd, manufacturer=h["manufacturer"], model=h["model"],
                    measurement_equipment=h.get("measurement_equipment", ""),
                    document_creation_date=h.get("document_creation_date", ""))
        write_usd(f"{OUT}/usd/camera_{name}.usda", "camera_" + name, "wavelength:sensitivity", prov,
                  ["R", "G", "B"], wl, [[v / scale for v in r] for r in rows], res, scale, "Apache-2.0")
        table.append((f"camera/{name}", 3, res))

    # --- older cameras (CSV rows: label,start,step,values) ---
    for p in sorted(glob.glob(f"{SRC}/docs/tex/figures_src/data/camera/*.csv")):
        rows_raw = [r for r in csv.reader(open(p)) if r and not r[0].startswith("#")]
        labels = [r[0] for r in rows_raw]
        start, step = float(rows_raw[0][1]), float(rows_raw[0][2])
        vals = [[float(x) for x in r[3:]] for r in rows_raw]
        wl = [start + step * i for i in range(len(vals[0]))]
        scale = max(max(r) for r in vals)
        name = os.path.basename(p)[:-4]
        res = encode(name, scale, 0, labels, wl, vals, f"{OUT}/exr/camera_{name}.exr")
        prov = dict(source="docs/tex/figures_src/data/camera/" + os.path.basename(p), origin=wd,
                    upstream="Data from http://www.cis.rit.edu/jwgu/research/camspec/camspec_database.txt")
        write_usd(f"{OUT}/usd/camera_{name}.usda", "camera_" + name, "wavelength:sensitivity", prov, labels,
                  wl, [[v / scale for v in r] for r in vals], res, scale, "Apache-2.0 (upstream camspec data, see PROVENANCE.md)")
        table.append((f"camera/{name}", len(vals), res))

    # --- CIE tables ---
    cie = f"{SRC}/docs/tex/figures_src/data/cie"
    sets = [("CIE_illum_FLs", [f"FL{i}" for i in range(1, 13)] + [f"FL3_{i}" for i in range(1, 16)], 0, "wavelength:emission"),
            ("CIE_illum_LEDs", ["LED_B1", "LED_B2", "LED_B3", "LED_B4", "LED_B5", "LED_BH1", "LED_RGB1", "LED_V1", "LED_V2"], 0, "wavelength:emission"),
            ("CIE_xyz_1931_2deg", ["xbar", "ybar", "zbar"], 0, "wavelength:sensitivity"),
            ("CIE_xyz_1964_10deg", ["xbar", "ybar", "zbar"], 0, "wavelength:sensitivity"),
            ("CIE_lms_cf_2deg", ["lbar", "mbar", "sbar"], 0, "wavelength:sensitivity"),
            ("CIE_lms_cf_10deg", ["lbar", "mbar", "sbar"], 0, "wavelength:sensitivity")]
    for name, labels, refl, attr in sets:
        rr = [r for r in csv.reader(open(f"{cie}/{name}.csv")) if r]
        wl = [float(r[0]) for r in rr]
        cols = [[float(r[c + 1]) if r[c + 1].strip() else 0.0 for r in rr] for c in range(len(rr[0]) - 1)]
        assert len(cols) == len(labels), (name, len(cols))
        cols = [[max(0.0, v) for v in c] for c in cols]
        scale = max(max(c) for c in cols)
        res = encode(name, scale, refl, labels, wl, cols, f"{OUT}/exr/{name}.exr")
        meta = json.load(open(f"{cie}/{name}.csv_metadata.json"))
        prov = dict(source="docs/tex/figures_src/data/cie/" + name + ".csv", origin=wd,
                    cie_doi=meta["identifier"]["identifier"], cie_title=meta["titles"][0]["title"],
                    column_labels="inferred from column order (CIE 015:2018); not in the source" if "illum" in name else "")
        write_usd(f"{OUT}/usd/{name}.usda", name, attr, prov, labels, wl, [[v / scale for v in c] for c in cols], res, scale,
                  "CC BY-SA 4.0 (CIE)")
        table.append((name, len(cols), res))

    # --- Roscolux gels: label,start,step,transmission... ---
    rr = [r for r in csv.reader(open(f"{SRC}/docs/tex/figures_src/data/rosco/roscolux.csv")) if r]
    labels = [r[0].lstrip("#") for r in rr]
    start, step = float(rr[0][1]), float(rr[0][2])
    vals = [[float(x) for x in r[3:]] for r in rr]
    n = min(len(v) for v in vals)
    vals = [v[:n] for v in vals]
    wl = [start + step * i for i in range(n)]
    seen = {}
    ul = []
    for l in labels:
        k = ident(l); seen[k] = seen.get(k, 0) + 1
        ul.append(l if seen[k] == 1 else f"{l} dup{seen[k]}")
    vals = [[min(1.0, max(0.0, x)) for x in v] for v in vals]
    res = encode("roscolux", 1.0, 1, ul, wl, vals, f"{OUT}/exr/roscolux.exr")
    prov = dict(source="docs/tex/figures_src/data/rosco/roscolux.csv", origin=wd,
                note="transmittance of Roscolux gels; stored as wavelength:reflectance (a [0,1] spectrum)")
    write_usd(f"{OUT}/usd/roscolux.usda", "roscolux", "wavelength:reflectance", prov, ul, wl, vals, res, 1.0,
              "see PROVENANCE.md")
    table.append(("roscolux", len(vals), res))

    # --- ENCODING.md ---
    with open(f"{OUT}/ENCODING.md", "w") as f:
        f.write(f"# Encoding results\n\nGenerated by `tools/convert_physlight.py`. Spectra are normalised to their peak; budget: "
                f"max absolute error {TOL} on 400 one-nm cells. `cosine8 err` is the 8-coefficient fit alone; `chosen` is the form EXT-004's "
                f"`spv_fit_auto` picks (knots = adaptive curve).\n\n| set | spectra | cosine-8 ok | knot curves | max knots | worst cosine-8 err | worst chosen err |\n|---|---|---|---|---|---|---|\n")
        for n, c, res in table:
            f.write(f"| {n} | {c} | {sum(r['form']=='cosine8' for r in res)} | {sum(r['form']=='knots' for r in res)} | "
                    f"{max(r['knots'] for r in res)} | {max(r['err8'] for r in res):.4f} | {max(r['err'] for r in res):.4f} |\n")
    print(open(f"{OUT}/ENCODING.md").read())


main()
