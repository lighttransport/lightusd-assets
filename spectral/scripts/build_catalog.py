#!/usr/bin/env python3
"""Regenerate manifest.jsonl, per-dataset SHA256SUMS/PROVENANCE.md, LICENSES.md, CATALOG.md, SVG previews and
reports/acquisition-summary.md from config/sources.json and the files on disk. Deterministic; stdlib only."""
import glob, hashlib, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROOT)
CFG = json.load(open(f"{ROOT}/config/sources.json"))
S = {s["id"]: s for s in CFG["sources"]}
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
CK = json.load(open(f"{ROOT}/.cache/checksums.json")) if os.path.exists(f"{ROOT}/.cache/checksums.json") else {}

DATASETS = {  # dir -> (source id, asset type, count text, wavelength range, sampling, native format)
    "open/refractiveindex": ("refractiveindex", "optical constants (n, k)", None, "varies (0.1-100 um sources; EXR 380-780 nm)", "native tables; EXR 5 nm", "YAML (tabulated nk / Sellmeier formulas)"),
    "open/hyperspectral-envmaps": ("hyperspectral-envmaps", "environment maps (spectral radiance)", "2 of 10 scenes", "400-700 nm", "10 nm; 768x384 px (resized from 2088x1044)", "MATLAB .mat (H x W x 31)"),
    "noncommercial/jiang-camspec": ("jiang-camspec", "camera system sensitivity (relative)", "28 cameras x RGB", "400-720 nm", "10 nm", "text"),
}


def files_of(d):
    return sorted(os.path.relpath(f, REPO) for f in glob.glob(f"{ROOT}/{d}/**/*", recursive=True) if os.path.isfile(f) and not f.endswith("SHA256SUMS"))


def count_spectra(d):
    n = 0
    for p in glob.glob(f"{ROOT}/{d}/usd/*.usda"):
        n += len(re.findall(r"float2\[\] wavelength:", open(p, encoding="utf-8").read()))
    return n


def provenance(d, sid):
    s = S[sid]; c = json.load(open(f"{ROOT}/{d}/conversion.json")) if os.path.exists(f"{ROOT}/{d}/conversion.json") else {}
    ck = CK.get(sid, {})
    src = (f"git {ck.get('git')} @ `{ck.get('rev')}`" if "git" in ck else
           "Zenodo record " + ck.get("zenodo", "?") + "; files: " + ", ".join(f"`{k}` (sha256 `{v['sha256'][:16]}...`)" for k, v in ck.get("files", {}).items()))
    t = f"""# Provenance: {s['name']}

- Source: <{s['url']}>  {('DOI ' + s['doi']) if s.get('doi') else ''}
- Retrieved from: {src}
- Retrieval date: 2026-12-18
- Data licence: **{s['data_license']}** (evidence: {s['license_evidence'] or 'n/a'}); commercial use: {s['commercial_use']}
- Measured or inferred: {s['measured_or_inferred']}
""" + ("- Converted by: `scripts/convert_hdri.py` (lightusd-assets); images: " + str(len(glob.glob(f"{ROOT}/{d}/exr/*.exr"))) + "\n" if sid == "hyperspectral-envmaps" else f"""- Converted by: `scripts/normalize.py` (lightusd-assets); USD keeps the native samples, the EXR is a common-grid export.
- Spectra converted: {count_spectra(d)} (USD `float2[] wavelength:*` attributes).
""")
    if sid == "hyperspectral-envmaps":
        t += """- Scenes converted: `indoor_scene1`, `outdoor_scene1` (of 6 outdoor + 4 indoor). Each EXR is **lossy and resized** (see below); the source archives are not committed.
- Attribution (CC BY 4.0): T. Morimoto, J. M. M. Linhares, S. M. C. Nascimento, H. E. Smithson, "How many surfaces can you distinguish by color? Real environmental lighting increases discriminability of surface colors", Optics Express (in press); data acquisition: T. Morimoto, S. Kishigami, J. M. M. Linhares, S. M. C. Nascimento, H. E. Smithson, "Hyperspectral environmental illumination maps: characterizing directional spectral variation in natural environments", Optics Express 27(22), 32277-32293 (2019), <https://doi.org/10.1364/OE.27.032277>. Dataset DOI 10.5281/zenodo.13384475.
- Source data: spectral radiance in W m^-2 sr^-1 nm^-1, 400-700 nm at 10 nm, about 2088 x 1044 pixels, variable `radiance` in the `.mat`. Calibration beyond those stated units is not documented; nothing was re-calibrated or exposure-adjusted. Projection is not stated in the record; the 2:1 aspect suggests equirectangular and the USD stub marks it as assumed.
- Processing (`scripts/convert_hdri.py --size 768x384 ...`; `indoor_scene1`: `--ac-bits 10 --ac-bits-last 8 --jxl-mantissa 9`, `outdoor_scene1`: `--ac-bits 9 --ac-bits-last 8 --jxl-mantissa 9`, each tuned to about 5 MB): area-average resize in linear radiance, Fourier spectral layout (Fichet and Peters; DC mean plus AC coefficients quantised to 10 bits at the first frequency down to 8 at the last), stored with TinyEXR's `EXR_COMPRESSION_JXL` and a 9-bit mantissa rounding of the float channels (the lossy variant of its plain-C JPEG XL codec; true VarDCT JPEG XL needs libjxl and applies to colour channels only, so it is not used). Reading needs a TinyEXR built with `EXR_ENABLE_JXL_DECODE`.
- Measured loss (decoded EXR vs resized source, spectrum L2 relative error, radiance-weighted mean / 99th percentile): `indoor_scene1` 1.0 % / 1.3 % (total radiance ratio 1.0006), `outdoor_scene1` 0.36 % / 0.53 % (ratio 1.0002). Resizing from 2088 x 1044 discards fine angular detail (small bright sources lose peak radiance).
- Previews: `preview/<scene>.png` is an sRGB preview of each decoded EXR (`scripts/preview_hdri.py`: CIE 1931 XYZ integrated over the 400-700 nm bands, linear sRGB, auto exposure at the 90th-percentile luminance, Reinhard tone map). For eyeballing only; it is not colour-managed and the missing 380-400 / 700-780 nm make saturated blues and reds slightly dim.
- Limitations: a hemispherical-sphere environment, not a calibrated HDR light probe of the whole sphere under all conditions; sun saturation and clipping in the source are not documented.
"""
    elif sid == "refractiveindex":
        t += f"""- Selection: {sum(v[0] for v in c.get('summary', {}).values())} materials chosen by `scripts/normalize.py` (page with the best 400-700 nm coverage, tabulated n and k preferred; list in `SELECTION.md`). Pages given as dispersion formulas (Sellmeier / Cauchy) are evaluated on a 5 nm grid and labelled `formula-evaluated` with their coefficients; they are fits of measured data, not direct measurements.
- Values with |x| < 1e-30 (below float32; extreme k from source tables) written as 0: {c.get('flushed_below_1e_30', 'n/a')} values.
- EXR: one pixel per channel (`<material>_n`, `<material>_k`), 380-780 nm at 5 nm, linear inside the measured range only; materials that do not cover 380-780 nm are USD-only. Channel names are in `exr/*.channels.json`. Values are n and k (not normalised).
- Limitations: n,k are optical constants, not BSDFs; temperature/medium and film vs bulk are in the source pages (`about.yml`), not copied here.
"""
    else:
        t += """- Cameras are complete camera systems (lens, filters, sensor), relative sensitivities, not absolute QE and not sensor-only. Use only for noncommercial work under CC BY-NC-SA 4.0 (attribution: Jiang, Liu, Gu, Susstrunk, WACV 2013; share-alike).
- EXR: one pixel per camera channel (`<camera>_R|G|B`), 400-720 nm at 10 nm.
"""
    open(f"{ROOT}/{d}/PROVENANCE.md", "w", encoding="utf-8").write(t)


def svg(path, title, series, xlab="wavelength (nm)", ylab=""):
    W, H, L, B = 640, 360, 60, 40
    xs = [x for _, pts in series for x, _ in pts]; ys = [y for _, pts in series for _, y in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(0, min(ys)), max(ys) * 1.05
    px = lambda x: L + (x - x0) / (x1 - x0) * (W - L - 10); py = lambda y: H - B - (y - y0) / (y1 - y0) * (H - B - 25)
    cols = ["#d95f02", "#1b9e77", "#7570b3", "#e7298a", "#66a61e", "#e6ab02"]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif" font-size="11">', f'<rect width="{W}" height="{H}" fill="white"/>',
         f'<text x="{L}" y="16" font-size="13">{title}</text>', f'<line x1="{L}" y1="{H-B}" x2="{W-10}" y2="{H-B}" stroke="#444"/><line x1="{L}" y1="{H-B}" x2="{L}" y2="25" stroke="#444"/>',
         f'<text x="{W/2}" y="{H-8}">{xlab}</text><text x="6" y="30">{ylab}</text>']
    for i in range(5):
        x = x0 + (x1 - x0) * i / 4; o.append(f'<text x="{px(x)-10}" y="{H-B+14}">{x:.0f}</text>')
        y = y0 + (y1 - y0) * i / 4; o.append(f'<text x="{L-38}" y="{py(y)+4}">{y:.3g}</text>')
    for k, (name, pts) in enumerate(series):
        o.append(f'<polyline fill="none" stroke="{cols[k%6]}" stroke-width="1.5" points="' + " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in pts) + '"/>')
        o.append(f'<text x="{W-110}" y="{30+14*k}" fill="{cols[k%6]}">{name}</text>')
    open(path, "w").write("\n".join(o) + "\n</svg>\n")


def arr(p, scope, attr):
    t = open(p, encoding="utf-8").read(); i = t.index(f'def Scope "{scope}"')
    m = re.search(rf"float2\[\] wavelength:{attr}(?::\w+)? = \[(.*?)\]", t[i:], re.S)
    return [(float(a), float(b)) for a, b in re.findall(r"\(([^,()]+), ([^,()]+)\)", m.group(1))]


def previews():
    os.makedirs(f"{ROOT}/previews", exist_ok=True)
    m = f"{ROOT}/open/refractiveindex/usd/metals.usda"; g = f"{ROOT}/open/refractiveindex/usd/glasses.usda"
    cut = lambda pts: [p for p in pts if 380 <= p[0] <= 780]
    svg(f"{ROOT}/previews/metals_n.svg", "n of Au, Ag, Cu (refractiveindex.info, CC0)", [(s, cut(arr(m, s, "ior"))) for s in ("Au", "Ag", "Cu")], ylab="n")
    svg(f"{ROOT}/previews/metals_k.svg", "k of Au, Ag, Cu (refractiveindex.info, CC0)", [(s, cut(arr(m, s, "extinction"))) for s in ("Au", "Ag", "Cu")], ylab="k")
    svg(f"{ROOT}/previews/glass_n.svg", "n of Schott N-BK7, SF11, F2 (formula-evaluated)", [(s, arr(g, s, "ior")) for s in ("schott_N_BK7", "schott_SF11", "schott_F2")], ylab="n")
    c = f"{ROOT}/noncommercial/jiang-camspec/usd/cameras.usda"
    svg(f"{ROOT}/previews/camera_canon1dmk3.svg", "Canon 1D Mark III RGB (Jiang et al., NC)", [(ch, arr(c, "Canon_1DMarkIII", f"sensitivity:{ch}".split(":")[0])) for ch in "R"], ylab="relative")


def main():
    for d, (sid, *_r) in DATASETS.items():
        provenance(d, sid)
        open(f"{ROOT}/{d}/SHA256SUMS", "w").write("".join(f"{sha(os.path.join(REPO, f))}  {os.path.relpath(os.path.join(REPO, f), ROOT + '/' + d)}\n" for f in files_of(d)))
    try: previews()
    except Exception as e: print("previews skipped:", e)
    with open(f"{ROOT}/manifest.jsonl", "w", encoding="utf-8") as m:
        for d, (sid, atype, *_r) in DATASETS.items():
            for f in files_of(d) + [os.path.relpath(f"{ROOT}/{d}/SHA256SUMS", REPO)]:
                p = os.path.join(REPO, f)
                m.write(json.dumps(dict(path=f, dataset=sid, bundle=S[sid].get("bundle"), asset_type=atype, bytes=os.path.getsize(p), sha256=sha(p),
                                        data_license=S[sid]["data_license"], source_url=S[sid]["url"], doi=S[sid].get("doi", ""), status=S[sid]["status"],
                                        measured_or_inferred=S[sid]["measured_or_inferred"]), ensure_ascii=False) + "\n")
    # LICENSES.md
    L = ["# Licences of the spectral assets\n", "Data licences are separate from code licences and from permission to redistribute. 'unknown' means the source states no data licence we could read: such data are catalogued but not committed.\n",
         "| Dataset | Data licence | Commercial use | Evidence | Where |", "|---|---|---|---|---|"]
    for s in CFG["sources"]:
        where = next((d for d, v in DATASETS.items() if v[0] == s["id"]), "physlight/" if s["id"] in ("physlight", "cie-tables") else "(not committed)")
        L.append(f"| {s['name']} | {s['data_license']} | {s['commercial_use']} | {s['license_evidence'] or 'none found'} | {where} |")
    L.append("\nThe tools in `scripts/` and `examples/` are covered by the repository licence. `noncommercial/` data must not be used commercially and are share-alike (CC BY-NC-SA 4.0).\n")
    open(f"{ROOT}/LICENSES.md", "w", encoding="utf-8").write("\n".join(L))
    # CATALOG.md
    C = ["# Spectral asset catalog\n", "Generated by `scripts/build_catalog.py` from `config/sources.json` and the files on disk. 'Measured / inferred' follows the source description; derived quantities are labelled in each PROVENANCE.md.\n",
         "| Dataset | Asset type | Measured / inferred | Count | Wavelength range | Sampling | Native format | Size | Data license | Commercial use | Acquisition status | Local path | Source / DOI |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in CFG["sources"]:
        dd = next((d for d, v in DATASETS.items() if v[0] == s["id"]), None)
        if dd:
            v = DATASETS[dd]; size = f"{sum(os.path.getsize(os.path.join(REPO, f)) for f in files_of(dd))/1024:.0f} KB"
            n = v[2] or f"{count_spectra(dd)} spectra"
            C.append(f"| {s['name']} | {v[1]} | {s['measured_or_inferred']} | {n} | {v[3]} | {v[4]} | {v[5]} | {size} | {s['data_license']} | {s['commercial_use']} | {s['status']} | `spectral/{dd}/` | [{s.get('doi') or 'link'}]({s['url']}) |")
        else:
            C.append(f"| {s['name']} | {s['category']} | {s['measured_or_inferred']} | n/a | n/a | n/a | n/a | n/a | {s['data_license']} | {s['commercial_use']} | {s['status']}: {s['reason']} | {'`physlight/`' if s['id'] in ('physlight','cie-tables') else 'not committed'} | [{s.get('doi') or 'link'}]({s['url']}) |")
    C += ["", "## Notes by asset type", "",
          "- **Optical constants** (`open/refractiveindex`): n and k versus wavelength. Usable for Fresnel/dielectric/metal models and Sellmeier dispersion in a spectral renderer. Not BSDFs; no roughness or layer information. Formula pages are fits of measurements, evaluated at 5 nm.",
          "- **Measured camera system curves** (`noncommercial/jiang-camspec`, `physlight/`): relative sensitivities of whole camera systems (lens, filters, sensor); fine for camera RGB simulation up to scale, not for absolute QE. Jiang data are noncommercial (CC BY-NC-SA 4.0).",
          "- **Estimated camera curves** (Eilat, parts of ssf-data, Camera Spectra): inferred, not committed (terms not read / not stated).",
          "- **Illuminants and filters** (`physlight/`): CIE FL/LED tables and Roscolux gels, see `physlight/PROVENANCE.md`.",
          "- **Spectral BRDF, environment maps, textures**: not committed (size, and mostly unspecified licences). `scripts/convert_brdf.py`, `convert_hdri.py`, `convert_texture.py` convert them to spectral EXR + a USD stub after you download them.",
          "- Skin (NIST), cine lights (Open Film Tools), PhotoLED, USGS/ECOSTRESS/Munsell: catalogued only. See status column for the blocker. None of the committed sets is a complete quantitative rendering input on its own (no calibrated illuminants beyond CIE tables, no BRDFs).",
          "", "## Previews", "", "![metals n](previews/metals_n.svg) ![metals k](previews/metals_k.svg)", "", "![glass n](previews/glass_n.svg)", ""]
    open(f"{ROOT}/CATALOG.md", "w", encoding="utf-8").write("\n".join(C))
    # report
    tot = sum(os.path.getsize(os.path.join(d, x)) for d, _, fs in os.walk(ROOT) if ".cache" not in d.split(os.sep) for x in fs)
    st = {}
    for s in CFG["sources"]: st[s["status"]] = st.get(s["status"], 0) + 1
    R = f"""# Acquisition summary

Run date 2026-12-18. Generated by `scripts/build_catalog.py`; the narrative sections were written by hand.

- Sources discovered: {len(CFG['sources'])} (seed list of source.md; PhysLight added earlier under `physlight/`).
- Status counts: {', '.join(f'{k}: {v}' for k, v in sorted(st.items()))}.
- Downloaded and converted in this run: refractiveindex.info database (git, 47 MB checkout in the ignored cache; 105 curated materials committed) and Jiang et al. camera sensitivities (28 cameras, 0.03 MB). Already present from the earlier PhysLight task: CIE tables, cameras, Roscolux.
- Disk: `spectral/` is {tot/1e6:.1f} MB committed content; raw downloads live in `spectral/.cache` (ignored, ~{sum(os.path.getsize(os.path.join(d, x)) for d, _, fs in os.walk(ROOT + '/.cache') for x in fs)/1e6:.0f} MB). No file exceeds 5 MB.
- Assets by category (committed spectra): environment maps 2 images, optical constants {count_spectra('open/refractiveindex')}, camera sensitivities {count_spectra('noncommercial/jiang-camspec')}.

## Not acquired, and why
""" + "\n".join(f"- **{s['name']}** ({s['status']}): {s['reason']}" for s in CFG["sources"] if s["id"] in S and s["status"] not in ("downloaded", "verified")) + """

## Unresolved questions
- Data licences for Open Film Tools lights/cameras, RGL, NIST skin, USGS, ECOSTRESS, Munsell, SSF Data, Camera Spectra, SpecTex, CAVE, Bonn BTF and hpBRDF were not established (pages JavaScript-rendered, no licence stated, or access blocked). Nothing from them was committed.
- DTU Orbit (PhotoLED) returned HTTP 403 to automated access; it was not retried or bypassed.
- The CIE FL/LED column labels in `physlight/` are inferred from column order.

## Optional large downloads (not done)
- Hyperspectral environment maps, CC BY 4.0: 8 of 10 scenes not converted (each archive ~135 MB; `python3 scripts/fetch.py hyperspectral-envmaps --only <scene>.zip`, then `scripts/convert_hdri.py`). Downloads use 4 parallel range requests because Zenodo serves a single stream at tens of KB/s.
- RGL spectral BRDFs and hpBRDF (about 13 GB per material): use `scripts/convert_brdf.py` after downloading; Hugging Face and RGL terms must be read first.
- CAVE / SpecTex / Bonn BTF: `scripts/convert_texture.py`.

## Validation
- `python3 scripts/validate.py`: sizes, monotonic wavelength grids, non-finite values, plausible ranges per kind, EXR load and channel counts, manifest hashes.
- `python3 -m unittest discover -s tests`: resampling (no extrapolation), analytic integration (equal-energy white, flat reflectance), Fresnel case, PNG16 reader, synthetic BRDF round trip, registry fields.
- Not run: Mitsuba 3 and PBRT-v4 smoke tests (neither installed; scenes are generated by `examples/export_scenes.py`), `convert_brdf.py rgl`, `convert_hdri.py` from a real `.mat` (needs scipy), `convert_texture.py cave` on real CAVE data (tested on a synthetic PNG only).

## Recommended bundles
- Minimal production-compatible bundle: `open/refractiveindex` (CC0) plus the CIE tables and PhysLight cameras (Apache-2.0 / CC BY-SA 4.0 with share-alike for CIE) from `physlight/`. Excludes everything noncommercial or of unknown licence.
- Research bundle: the above plus `noncommercial/jiang-camspec`, and the large downloads above once their terms are read.
"""
    open(f"{ROOT}/reports/acquisition-summary.md", "w", encoding="utf-8").write(R)
    print("catalog, manifest, provenance, report written")


main()
