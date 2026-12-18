#!/usr/bin/env python3
"""Export a tiny spectral scene for Mitsuba 3 and PBRT-v4 from repository data (stdlib only).

  python3 examples/export_scenes.py        -> examples/mitsuba/scene.xml, examples/pbrt/scene.pbrt

A diffuse sphere whose reflectance is the normal-incidence Fresnel reflectance of gold (derived from the CC0
refractiveindex.info n,k; a stand-in for a measured diffuse reflectance, NOT a BRDF) lit by CIE FL2 (an area emitter in Mitsuba, a point light in PBRT) (column order inferred).
Renderer-specific syntax lives here only; the canonical data stay in open/. NOT run through Mitsuba or PBRT in this
repository (neither is installed); check them with `mitsuba -m scalar_spectral scene.xml` / `pbrt scene.pbrt`.
"""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "python"))
from integrate import REPO, read_usd, table

fl = [[float(x) for x in r] for r in csv.reader(open(f"{REPO}/physlight/src/docs/tex/figures_src/data/cie/CIE_illum_FLs.csv")) if r]
grid = list(range(400, 701, 10))
E = table([r[0] for r in fl], [r[2] for r in fl])
ri = f"{REPO}/spectral/open/refractiveindex/usd/metals.usda"
n_, k_ = table(*read_usd(ri, "Au", "ior")), table(*read_usd(ri, "Au", "extinction"))
R = lambda l: ((n_(l) - 1) ** 2 + k_(l) ** 2) / ((n_(l) + 1) ** 2 + k_(l) ** 2)
refl = ", ".join(f"{l}:{R(l):.5f}" for l in grid); emis = ", ".join(f"{l}:{E(l):.5f}" for l in grid)
os.makedirs(f"{HERE}/mitsuba", exist_ok=True); os.makedirs(f"{HERE}/pbrt", exist_ok=True)
open(f"{HERE}/mitsuba/scene.xml", "w").write(f'''<scene version="3.0.0">
  <default name="spp" value="64"/>
  <integrator type="path"/>
  <sensor type="perspective"><float name="fov" value="35"/>
    <transform name="to_world"><lookat origin="0,0,5" target="0,0,0" up="0,1,0"/></transform>
    <film type="hdrfilm"><integer name="width" value="256"/><integer name="height" value="256"/><string name="pixel_format" value="rgb"/></film>
    <sampler type="independent"><integer name="sample_count" value="$spp"/></sampler></sensor>
  <shape type="sphere"><bsdf type="diffuse"><spectrum name="reflectance" value="{refl}"/></bsdf></shape>
  <shape type="rectangle"><transform name="to_world"><scale value="3"/><translate value="0,4,2"/><rotate x="1" angle="90"/></transform>
    <emitter type="area"><spectrum name="radiance" value="{emis}"/></emitter></shape>
</scene>
''')
pv = lambda f: " ".join(f"{l} {f(l):.5f}" for l in grid)
open(f"{HERE}/pbrt/scene.pbrt", "w").write(f'''LookAt 0 0 5  0 0 0  0 1 0
Camera "perspective" "float fov" 35
Film "rgb" "integer xresolution" 256 "integer yresolution" 256 "string filename" "scene.exr"
Sampler "independent" "integer pixelsamples" 64
Integrator "path"
WorldBegin
AttributeBegin
  LightSource "point" "point3 from" [0 4 2] "spectrum I" [ {pv(E)} ] "float power" 2000
AttributeEnd
Material "diffuse" "spectrum reflectance" [ {pv(R)} ]
Shape "sphere" "float radius" 1
''')
print("wrote examples/mitsuba/scene.xml and examples/pbrt/scene.pbrt")
