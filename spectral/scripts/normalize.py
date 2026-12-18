#!/usr/bin/env python3
"""Convert cached source data to USD + spectral EXR (stdlib only; the EXR writer is the C tool).

  normalize.py ri      refractiveindex.info curated materials  -> open/refractiveindex/
  normalize.py jiang   Jiang et al. camera sensitivities       -> noncommercial/jiang-camspec/
  normalize.py all

Needs the EXR encoder: build it with  scripts/build_encoder.sh  (uses $LIGHTRT_ROOT for spectrum_fit.c
and TinyEXR). Native samples are kept in USD; the EXR is a common-grid export (380-780 nm, 5 nm,
linear inside the measured range only, no extrapolation). Guards: any file > 5 MB is refused.
"""
import glob, hashlib, json, math, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, ".cache")
ENC = os.path.join(ROOT, ".cache", "physlight_encode")
LIMIT = 5 * 1024 * 1024
GRID = [380 + 5 * i for i in range(81)]


def ident(s):
    s = re.sub(r"[^A-Za-z0-9_]", "_", s.strip()).strip("_")
    return ("_" + s) if not s or s[0].isdigit() else s


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def guard(path):
    if os.path.getsize(path) > LIMIT:
        raise SystemExit(f"{path} exceeds the 5 MB per-asset limit")


def interp(wl, v, x):
    """linear inside [wl[0], wl[-1]], None outside (no extrapolation)."""
    if x < wl[0] - 1e-9 or x > wl[-1] + 1e-9:
        return None
    lo, hi = 0, len(wl) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if wl[m] <= x: lo = m
        else: hi = m
    if wl[hi] == wl[lo]:
        return v[lo]
    t = (x - wl[lo]) / (wl[hi] - wl[lo])
    return v[lo] + t * (v[hi] - v[lo])


def run_encoder(name, scale, labels, wl, rows, exr_path):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(f"{ident(name)} {scale!r} 0 {len(rows)} {len(wl)}\n" + " ".join(repr(float(w)) for w in wl) + "\n")
        for l, r in zip(labels, rows):
            f.write(ident(l) + " " + " ".join(repr(float(x)) for x in r) + "\n")
    out = subprocess.run([ENC, f.name, exr_path, "0.01"], check=True, capture_output=True, text=True).stdout
    os.unlink(f.name)
    guard(exr_path)
    return [dict(zip(("label", "form", "knots", "err8", "err"), l.split()[:5])) for l in out.strip().splitlines()]


FLUSHED = [0]


def usd_f2(wl, v):
    """float2 array text. Values with |x| < 1e-30 (below float32 range, e.g. k = 1e-239 in a source table) are
    written as 0 and counted in FLUSHED; the count is printed and recorded in PROVENANCE.md."""
    def f(x):
        if x != 0 and abs(x) < 1e-30:
            FLUSHED[0] += 1
            return 0.0
        return x
    return "[" + ", ".join(f"({w:g}, {f(x):.9g})" for w, x in zip(wl, v)) + "]"


# ----------------------------------------------------------------------------- refractiveindex.info
RI = os.path.join(CACHE, "ri", "database", "data")
BOOKS = {  # group -> list of (label, path under data, book dir)
    "metals": [f"main/{m}" for m in "Ag Al Au Cu Fe Ni Cr Ti W Pt Pd Mg Co Mo Ta Zn Sn Pb V Zr Rh Ir Ru Nb Mn Be Bi In".split()],
    "semiconductors": [f"main/{m}" for m in "Si Ge GaAs GaP GaN InP InAs SiC C Si3N4 AlN CdS CdTe ZnTe TiN".split()],
    "dielectrics": [f"main/{m}" for m in "TiO2 ZnO ZnS ZnSe SiO2 Al2O3 MgF2 CaF2 LiF NaCl KBr BaF2 MgO ZrO2 HfO2 Ta2O5 Nb2O5 Fe2O3 Cu2O CuO Y2O3 SrTiO3 LiNbO3 BaTiO3 H2O D2O".split()],
    "glasses": [f"specs/schott/optical/{g}.yml" for g in "N-BK7 N-K5 N-BAK4 N-FK5 N-FK51A N-SK16 N-SK2 N-SK5 N-SSK5 N-SF5 N-SF6 N-SF11 N-SF10 N-SF57 SF2 SF5 SF10 SF11 F2 N-F2 LF5 K7 N-LAK9 N-LAK8 N-LAF2 N-BAF10 N-PSK3 P-BK7 N-KZFS4 N-BALF4".split()] +
               ["glass/misc/soda-lime", "glass/misc/BGG", "glass/misc/Pilkington-Optiwhite"],
    "polymers": ["organic/(C5H8O2)n - poly(methyl methacrylate)", "organic/(C8H8)n - polystyrene", "organic/(C16H14O3)n - polycarbonate",
                 "organic/(C10H8O4)n - polyethylene terephthalate", "organic/(C2H4)n - polyethylene", "organic/(C2H3Cl)n - polyvinyl chloride",
                 "organic/(C6H10O5)n - cellulose", "organic/(C2H6OSi)n - polydimethylsiloxane",
                 "other/commercial polymers/CR-39", "other/commercial polymers/Kapton", "other/commercial polymers/ZeonexE48R"],
}


def parse_page(path):
    t = open(path, encoding="utf-8").read()
    blocks = re.split(r"\n  - type:", "\n" + t[t.index("DATA:"):].split("\n", 1)[1] if "DATA:" in t else "")
    out = {"n": None, "k": None, "refs": "", "formula": None, "comments": ""}
    m = re.search(r"REFERENCES: \|\n((?:    .*\n)+)", t)
    if m: out["refs"] = re.sub(r"<[^>]+>", "", " ".join(x.strip() for x in m.group(1).splitlines()))
    for b in blocks:
        b = b.strip("\n")
        typ = b.split("\n", 1)[0].strip()
        body = b.split("\n", 1)[1] if "\n" in b else ""
        if typ.startswith("tabulated"):
            rows = [[float(x) for x in l.split()] for l in re.findall(r"^\s{6,}([-+0-9.eE ]+)$", body, re.M) if l.split()]
            rows = [r for r in rows if all(math.isfinite(x) for x in r)]
            if not rows: continue
            wl = [r[0] * 1000 for r in rows]
            if typ == "tabulated nk" and len(rows[0]) >= 3:
                out["n"] = out["n"] or (wl, [r[1] for r in rows]); out["k"] = out["k"] or (wl, [r[2] for r in rows])
            elif typ == "tabulated n": out["n"] = out["n"] or (wl, [r[1] for r in rows])
            elif typ == "tabulated k": out["k"] = out["k"] or (wl, [r[1] for r in rows])
        elif typ.startswith("formula") and out["n"] is None:
            num = int(typ.split()[1])
            rg = [float(x) for x in re.search(r"wavelength_range:\s*(.+)", body).group(1).split()]
            co = [float(x) for x in re.search(r"coefficients:\s*(.+)", body).group(1).split()]
            lo, hi = max(rg[0], 0.38), min(rg[1], 0.78)
            if num not in (1, 2, 5) or hi <= lo: continue
            xs = [lo + (hi - lo) * i / max(1, int(round((hi - lo) / 0.005))) for i in range(int(round((hi - lo) / 0.005)) + 1)]
            ns = []
            for l in xs:
                if num in (1, 2):
                    n2 = 1 + co[0]
                    for i in range(1, len(co) - 1, 2):
                        n2 += co[i] * l * l / (l * l - (co[i + 1] ** 2 if num == 1 else co[i + 1]))
                    ns.append(math.sqrt(n2))
                else:
                    ns.append(co[0] + sum(co[i] * l ** co[i + 1] for i in range(1, len(co) - 1, 2)))
            out["n"] = ([x * 1000 for x in xs], ns)
            out["formula"] = dict(number=num, wavelength_range_um=rg, coefficients=co)
    return out


def pages_of(book):
    p = os.path.join(RI, book)
    if os.path.isfile(p): return [p]
    return sorted(x for x in glob.glob(os.path.join(p, "**", "*.yml"), recursive=True) if not x.endswith("about.yml"))


def pick(book):
    best = None
    for p in pages_of(book):
        try: d = parse_page(p)
        except Exception: continue
        if not d["n"]: continue
        wl = d["n"][0]
        cover = min(wl[-1], 700) - max(wl[0], 400)
        full = wl[0] <= 380 + 1e-6 and wl[-1] >= 780 - 1e-6
        score = (cover >= 299, d["k"] is not None, full, -len(wl) if len(wl) > 800 else 0, cover)
        if cover < 299: continue
        if best is None or score > best[0]: best = (score, p, d)
    return best


def conv_ri(commit):
    out = os.path.join(ROOT, "open", "refractiveindex")
    os.makedirs(f"{out}/usd", exist_ok=True); os.makedirs(f"{out}/exr", exist_ok=True)
    rows_md = ["| group | material | page | n samples | k samples | source |", "|---|---|---|---|---|---|"]
    summary = {}
    for grp, books in BOOKS.items():
        usd = [f'#usda 1.0\n(\n    doc = "refractiveindex.info curated {grp} (CC0), converted by lightusd-assets"\n    unitForWavelength = "nanometers"\n)\n']
        labels, rows = [], []
        n_in = 0
        for b in books:
            r = pick(b)
            if not r: continue
            _, p, d = r
            name = re.sub(r"\.yml$", "", b.split("/", 1)[1]) if b.endswith(".yml") else b.split("/", 1)[1]
            rel = os.path.relpath(p, RI)
            mid = ident(name.split(" - ")[-1] if " - " in name else name.replace("optical/", ""))
            nwl, nv = d["n"]
            props = [f'        float2[] wavelength:ior = {usd_f2(nwl, nv)} (\n            interpolation = "linear"\n        )']
            if d["k"]:
                props.append(f'        float2[] wavelength:extinction = {usd_f2(*d["k"])} (\n            interpolation = "linear"\n        )')
            cd = {"source": f"refractiveindex.info-database data/{rel}", "licence": "CC0-1.0", "page": os.path.basename(p),
                  "references": d["refs"][:400], "kind": "formula-evaluated" if d["formula"] else "tabulated"}
            cd_s = "\n".join(f'            string {k} = {json.dumps(v, ensure_ascii=False)}' for k, v in cd.items())
            if d["formula"]:
                cd_s += f'\n            string formula = {json.dumps(json.dumps(d["formula"]))}'
            usd.append(f'def Scope "{mid}" (\n    customData = {{\n{cd_s}\n    }}\n)\n{{\n' + "\n".join(props) + "\n}\n")
            n_in += 1
            full = interp(nwl, nv, 380) is not None and interp(nwl, nv, 780) is not None
            if full:
                labels.append(mid + "_n"); rows.append([interp(nwl, nv, g) for g in GRID])
                if d["k"] and interp(*d["k"], 380) is not None and interp(*d["k"], 780) is not None:
                    labels.append(mid + "_k"); rows.append([interp(*d["k"], g) for g in GRID])
            rows_md.append(f"| {grp} | {mid} | {rel} | {len(nwl)} | {len(d['k'][0]) if d['k'] else 0} | {'formula' if d['formula'] else 'tabulated'} |")
        path = f"{out}/usd/{grp}.usda"
        open(path, "w", encoding="utf-8").write("\n".join(usd)); guard(path)
        if rows:
            run_encoder(grp, 1.0, labels, GRID, rows, f"{out}/exr/{grp}.exr")
            json.dump(dict(grid_nm=[380, 780, 5], channels=labels, layout="one pixel per channel (x), spectral bands 380-780 nm at 5 nm; values are n or k (not normalised)", resampled="linear within the measured range; materials not covering 380-780 nm are USD-only"),
                      open(f"{out}/exr/{grp}.channels.json", "w"), indent=1)
        summary[grp] = (n_in, len(rows))
    open(f"{out}/SELECTION.md", "w").write("# Selected pages\n\nFor each material the page with the best coverage of 400-700 nm (tabulated n and k preferred) was chosen automatically.\n\n" + "\n".join(rows_md) + "\n")
    print("refractiveindex:", summary, "values flushed below 1e-30:", FLUSHED[0])
    json.dump(dict(summary=summary, flushed_below_1e_30=FLUSHED[0]), open(f"{out}/conversion.json", "w"))


# ----------------------------------------------------------------------------- Jiang camspec
def conv_jiang():
    src = os.path.join(CACHE, "z3245883")
    lines = [l.rstrip("\n") for l in open(f"{src}/camspec_database.txt", encoding="utf-8", errors="replace")]
    cams, i = [], 0
    while i < len(lines):
        if lines[i].strip() and not re.match(r"^[0-9.eE+\-\s]+$", lines[i]):
            rows = [[float(x) for x in lines[i + k].split()] for k in (1, 2, 3)]
            cams.append((lines[i].strip(), rows)); i += 4
        else: i += 1
    out = os.path.join(ROOT, "noncommercial", "jiang-camspec")
    os.makedirs(f"{out}/usd", exist_ok=True); os.makedirs(f"{out}/exr", exist_ok=True)
    wl = [400 + 10 * k for k in range(len(cams[0][1][0]))]
    usd = ['#usda 1.0\n(\n    doc = "Jiang et al. 2013 camera spectral sensitivities (CC BY-NC-SA 4.0, noncommercial), converted by lightusd-assets"\n    unitForWavelength = "nanometers"\n)\n']
    labels, rows = [], []
    for name, rr in cams:
        cid = ident(name)
        usd.append(f'def Scope "{cid}" (\n    doc = {json.dumps(name)}\n    customData = {{\n        string source = "camspec_database.txt (Zenodo 10.5281/zenodo.3245883)"\n        string licence = "CC-BY-NC-SA-4.0"\n        string kind = "measured camera system, relative (not absolute QE)"\n    }}\n)\n{{')
        for ch, r in zip("RGB", rr):
            usd.append(f'    float2[] wavelength:sensitivity:{ch} = {usd_f2(wl, r)}')
            labels.append(f"{cid}_{ch}"); rows.append(r)
        usd.append("}\n")
    path = f"{out}/usd/cameras.usda"
    open(path, "w", encoding="utf-8").write("\n".join(usd)); guard(path)
    res = run_encoder("jiang", 1.0, labels, wl, rows, f"{out}/exr/cameras.exr")
    json.dump(dict(grid_nm=[400, 720, 10], channels=labels, layout="one pixel per channel"), open(f"{out}/exr/cameras.channels.json", "w"), indent=1)
    print("jiang:", len(cams), "cameras", sum(r["form"] == "knots" for r in res), "need knots")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if not os.path.exists(ENC): raise SystemExit("build the encoder first: scripts/build_encoder.sh")
    if what in ("ri", "all"): conv_ri(False)
    if what in ("jiang", "all"): conv_jiang()
