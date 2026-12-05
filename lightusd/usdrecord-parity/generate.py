#!/usr/bin/env python3
"""Generate the usdrecord-parity regression scenes and their textures.

    python3 generate.py [OUTDIR]        (default: this directory)

Each scene isolates one Storm/usdrecord behaviour that LightUSD's
check_usdrecord_parity.py compares (colour, depth, Neye, primId). Textures
are tiny deterministic PNGs. Re-running is byte-stable.
"""
import struct
import sys
import zlib
from pathlib import Path


# --------------------------------------------------------------------------
# textures (no third-party deps)

def write_png(path, w, h, pixel, channels=3):
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw.extend(pixel(x, y))
    color_type = {1: 0, 3: 2, 4: 6}[channels]
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))
    path.write_bytes(png)


def textures(out):
    t = out / "textures"
    t.mkdir(exist_ok=True)
    # 8x8 checker, sRGB colours.
    write_png(t / "checker.png", 64, 64, lambda x, y:
              (230, 80, 40) if ((x // 8) + (y // 8)) % 2 else (40, 120, 220))
    # Horizontal ramp for colour-space and wrap checks (raw data).
    write_png(t / "ramp.png", 64, 8, lambda x, y: (x * 4, x * 4, x * 4))
    # Roughness/metal stripes in separate channels (r = roughness, g = metallic).
    write_png(t / "rough_metal.png", 64, 64, lambda x, y:
              (40 if (x // 16) % 2 else 220, 255 if (y // 32) else 0, 0))
    # Tangent-space bumps: a grid of tilted normals.
    def nrm(x, y):
        dx = 0.35 if (x // 8) % 2 else -0.35
        dy = 0.35 if (y // 8) % 2 else -0.35
        z = (1 - dx * dx - dy * dy) ** 0.5
        return tuple(int(round((c * 0.5 + 0.5) * 255)) for c in (dx, dy, z))
    write_png(t / "bumps_normal.png", 64, 64, nrm)
    # Alpha disc for opacity / cutout.
    def disc(x, y):
        r = ((x - 31.5) ** 2 + (y - 31.5) ** 2) ** 0.5
        a = 255 if r < 20 else (0 if r > 28 else int(255 * (28 - r) / 8))
        return (250, 200, 60, a)
    write_png(t / "disc_rgba.png", 64, 64, disc, channels=4)


# --------------------------------------------------------------------------
# scene helpers

HEADER = '#usda 1.0\n(\n  upAxis = "{up}"\n  metersPerUnit = 1\n)\n'


def stage(body, up="Y"):
    return HEADER.format(up=up) + body


QUAD_UV = """def Mesh "{name}" (
  prepend apiSchemas = ["MaterialBindingAPI"]
) {{
  point3f[] points = [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]
  int[] faceVertexCounts = [4]
  int[] faceVertexIndices = [0, 1, 2, 3]
  texCoord2f[] primvars:st = [(0, 0), ({s}, 0), ({s}, {s}), (0, {s})] (interpolation = "vertex")
  normal3f[] normals = [(0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, 1)] (interpolation = "vertex")
  float3[] extent = [(-1, -1, 0), (1, 1, 0)]
  uniform token subdivisionScheme = "none"
  rel material:binding = </{mat}>
  double3 xformOp:translate = ({x}, {y}, {z})
  uniform token[] xformOpOrder = ["xformOp:translate"]
}}
"""


def quad(name, mat, x=0.0, y=0.0, z=0.0, s=1):
    return QUAD_UV.format(name=name, mat=mat, x=x, y=y, z=z, s=s)


def material(name, surface_inputs, shaders=""):
    """surface_inputs: list of lines (already formatted) for the PreviewSurface."""
    body = "\n".join("      " + line for line in surface_inputs)
    return f"""def Material "{name}" {{
    token outputs:surface.connect = </{name}/S.outputs:surface>
    def Shader "S" {{
      uniform token info:id = "UsdPreviewSurface"
{body}
      token outputs:surface
    }}
    def Shader "St" {{
      uniform token info:id = "UsdPrimvarReader_float2"
      string inputs:varname = "st"
      float2 outputs:result
    }}
{shaders}
}}
"""


def texture(name, mat, file, outputs, extra=()):
    lines = [f'uniform token info:id = "UsdUVTexture"',
             f"asset inputs:file = @{file}@",
             f"float2 inputs:st.connect = </{mat}/St.outputs:result>"]
    lines += list(extra)
    lines += [f"{t} outputs:{o}" for o, t in outputs]
    body = "\n".join("      " + line for line in lines)
    return f"""    def Shader "{name}" {{
{body}
    }}
"""


SPHERE = 'def Sphere "{name}" {{\n  double radius = {r}\n  double3 xformOp:translate = ({x}, {y}, {z})\n  uniform token[] xformOpOrder = ["xformOp:translate"]\n{extra}}}\n'


def sphere(name="Ball", r=1, x=0, y=0, z=0, extra=""):
    return SPHERE.format(name=name, r=r, x=x, y=y, z=z, extra=extra)


def bind(mat):
    return f'  prepend apiSchemas = ["MaterialBindingAPI"]\n'


# --------------------------------------------------------------------------
# scenes

def scenes():
    s = {}

    # --- textures --------------------------------------------------------
    s["tex_diffuse_srgb"] = stage(
        material("M", ['color3f inputs:diffuseColor.connect = </M/Tex.outputs:rgb>',
                       "float inputs:roughness = 0.7"],
                 texture("Tex", "M", "./textures/checker.png", [("rgb", "float3")],
                         ['token inputs:sourceColorSpace = "sRGB"']))
        + quad("Card", "M"))
    s["tex_diffuse_raw"] = stage(
        material("M", ['color3f inputs:diffuseColor.connect = </M/Tex.outputs:rgb>'],
                 texture("Tex", "M", "./textures/ramp.png", [("rgb", "float3")],
                         ['token inputs:sourceColorSpace = "raw"']))
        + quad("Card", "M"))
    s["tex_wrap_repeat_mirror"] = stage(
        material("R", ['color3f inputs:diffuseColor.connect = </R/Tex.outputs:rgb>'],
                 texture("Tex", "R", "./textures/checker.png", [("rgb", "float3")],
                         ['token inputs:wrapS = "repeat"', 'token inputs:wrapT = "repeat"']))
        + material("C", ['color3f inputs:diffuseColor.connect = </C/Tex.outputs:rgb>'],
                   texture("Tex", "C", "./textures/ramp.png", [("rgb", "float3")],
                           ['token inputs:wrapS = "clamp"', 'token inputs:wrapT = "clamp"',
                            'token inputs:sourceColorSpace = "raw"']))
        + quad("Repeat", "R", x=-1.1, s=3) + quad("Clamp", "C", x=1.1, s=2))
    s["tex_scale_bias"] = stage(
        material("M", ['color3f inputs:diffuseColor.connect = </M/Tex.outputs:rgb>'],
                 texture("Tex", "M", "./textures/ramp.png", [("rgb", "float3")],
                         ['token inputs:sourceColorSpace = "raw"',
                          "float4 inputs:scale = (0.5, 0.25, 1, 1)",
                          "float4 inputs:bias = (0.25, 0.5, 0, 0)"]))
        + quad("Card", "M"))
    s["tex_roughness_metallic"] = stage(
        material("M", ["color3f inputs:diffuseColor = (0.85, 0.6, 0.3)",
                       "float inputs:roughness.connect = </M/Tex.outputs:r>",
                       "float inputs:metallic.connect = </M/Tex.outputs:g>"],
                 texture("Tex", "M", "./textures/rough_metal.png",
                         [("r", "float"), ("g", "float")],
                         ['token inputs:sourceColorSpace = "raw"']))
        + quad("Card", "M"))
    s["tex_normal_map"] = stage(
        material("M", ["color3f inputs:diffuseColor = (0.7, 0.7, 0.7)",
                       "float inputs:roughness = 0.4",
                       "normal3f inputs:normal.connect = </M/Nrm.outputs:rgb>"],
                 texture("Nrm", "M", "./textures/bumps_normal.png", [("rgb", "float3")],
                         ['token inputs:sourceColorSpace = "raw"',
                          "float4 inputs:scale = (2, 2, 2, 1)",
                          "float4 inputs:bias = (-1, -1, -1, 0)"]))
        + quad("Card", "M"))
    s["tex_emissive"] = stage(
        material("M", ["color3f inputs:diffuseColor = (0.05, 0.05, 0.05)",
                       "color3f inputs:emissiveColor.connect = </M/Tex.outputs:rgb>"],
                 texture("Tex", "M", "./textures/checker.png", [("rgb", "float3")]))
        + quad("Card", "M"))

    # --- opacity ---------------------------------------------------------
    s["opacity_constant"] = stage(
        material("Back", ["color3f inputs:diffuseColor = (0.1, 0.5, 0.9)"])
        + material("Front", ["color3f inputs:diffuseColor = (0.9, 0.3, 0.1)",
                             "float inputs:opacity = 0.4"])
        + quad("Behind", "Back", z=-0.5, s=1) + quad("Glass", "Front", x=0.4, y=0.3, z=0.3))
    s["opacity_texture_cutout"] = stage(
        material("Back", ["color3f inputs:diffuseColor = (0.2, 0.8, 0.3)"])
        + material("Cut", ['color3f inputs:diffuseColor.connect = </Cut/Tex.outputs:rgb>',
                           "float inputs:opacity.connect = </Cut/Tex.outputs:a>",
                           "float inputs:opacityThreshold = 0.5"],
                   texture("Tex", "Cut", "./textures/disc_rgba.png",
                           [("rgb", "float3"), ("a", "float")]))
        + quad("Behind", "Back", z=-0.5) + quad("Leaf", "Cut", z=0.3))

    # --- primvars --------------------------------------------------------
    s["displayColor_vertex"] = stage("""def Mesh "Tri" {
  point3f[] points = [(-1, -1, 0), (1, -1, 0), (0, 1, 0)]
  int[] faceVertexCounts = [3]
  int[] faceVertexIndices = [0, 1, 2]
  uniform token subdivisionScheme = "none"
  color3f[] primvars:displayColor = [(1, 0, 0), (0, 1, 0), (0, 0, 1)] (interpolation = "vertex")
}
""")
    s["displayColor_uniform_faceVarying"] = stage("""def Mesh "Strip" {
  point3f[] points = [(-2, -1, 0), (0, -1, 0), (2, -1, 0), (-2, 1, 0), (0, 1, 0), (2, 1, 0)]
  int[] faceVertexCounts = [4, 4]
  int[] faceVertexIndices = [0, 1, 4, 3, 1, 2, 5, 4]
  uniform token subdivisionScheme = "none"
  color3f[] primvars:displayColor = [(0.9, 0.2, 0.2), (0.2, 0.9, 0.2)] (interpolation = "uniform")
}
def Mesh "FV" {
  point3f[] points = [(-1, -3, 0), (1, -3, 0), (1, -1.5, 0), (-1, -1.5, 0)]
  int[] faceVertexCounts = [4]
  int[] faceVertexIndices = [0, 1, 2, 3]
  uniform token subdivisionScheme = "none"
  color3f[] primvars:displayColor = [(1, 1, 0), (0, 1, 1), (1, 0, 1), (1, 1, 1)] (interpolation = "faceVarying")
}
""")
    s["displayOpacity"] = stage(sphere("Back", r=1, z=-1.5, extra=
        '  color3f[] primvars:displayColor = [(0.1, 0.4, 0.9)]\n')
        + sphere("Front", r=0.8, x=0.3, extra=
        '  color3f[] primvars:displayColor = [(0.9, 0.5, 0.1)]\n'
        '  float[] primvars:displayOpacity = [0.5]\n'))

    # --- geometry --------------------------------------------------------
    s["implicit_prims"] = stage("""def Cylinder "Cyl" {
  double height = 2
  double radius = 0.5
  double3 xformOp:translate = (-2.2, 0, 0)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
def Cone "Cone" {
  double height = 2
  double radius = 0.7
  double3 xformOp:translate = (0, 0, 0)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
def Capsule "Cap" {
  double height = 1.2
  double radius = 0.5
  uniform token axis = "X"
  double3 xformOp:translate = (2.2, 0, 0)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
""")
    s["subdiv_catmullclark"] = stage("""def Mesh "Cage" {
  point3f[] points = [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1), (-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)]
  int[] faceVertexCounts = [4, 4, 4, 4, 4, 4]
  int[] faceVertexIndices = [0, 1, 2, 3, 5, 4, 7, 6, 4, 0, 3, 7, 1, 5, 6, 2, 3, 2, 6, 7, 4, 5, 1, 0]
  uniform token subdivisionScheme = "catmullClark"
  float3 xformOp:rotateXYZ = (25, 35, 0)
  uniform token[] xformOpOrder = ["xformOp:rotateXYZ"]
}
""")
    s["xform_hierarchy_scale"] = stage("""def Xform "Root" {
  double3 xformOp:scale = (1, 0.5, 1)
  float3 xformOp:rotateXYZ = (0, 0, 30)
  uniform token[] xformOpOrder = ["xformOp:rotateXYZ", "xformOp:scale"]
  def Sphere "A" {
    double3 xformOp:translate = (-1.2, 0, 0)
    uniform token[] xformOpOrder = ["xformOp:translate"]
  }
  def Cube "B" {
    double size = 1.4
    double3 xformOp:translate = (1.2, 0, 0)
    uniform token[] xformOpOrder = ["xformOp:translate"]
  }
}
""")
    s["native_instancing"] = stage("""def Xform "Proto" (
  instanceable = true
) {
  def Sphere "Ball" {
    double radius = 0.5
    color3f[] primvars:displayColor = [(0.3, 0.8, 0.4)]
  }
}
def Xform "I0" (
  instanceable = true
  prepend references = </Proto>
) {
  double3 xformOp:translate = (-1.5, 0, 0)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
def Xform "I1" (
  instanceable = true
  prepend references = </Proto>
) {
  double3 xformOp:translate = (1.5, 0.5, 0)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
""").replace('def Xform "Proto" (\n  instanceable = true\n)', 'class Xform "Proto"')
    s["point_instancer"] = stage("""def PointInstancer "PI" {
  point3f[] positions = [(-2, 0, 0), (0, 0.6, 0), (2, 0, 0), (0, -1.4, 0.5)]
  int[] protoIndices = [0, 1, 0, 1]
  quath[] orientations = [(1, 0, 0, 0), (0.924, 0.383, 0, 0), (0.924, 0, 0.383, 0), (1, 0, 0, 0)]
  float3[] scales = [(1, 1, 1), (0.8, 0.8, 0.8), (0.6, 1.2, 0.6), (1, 1, 1)]
  rel prototypes = [</PI/Protos/Ball>, </PI/Protos/Box>]
  def Scope "Protos" {
    def Sphere "Ball" {
      double radius = 0.6
      color3f[] primvars:displayColor = [(0.9, 0.4, 0.2)]
    }
    def Cube "Box" {
      double size = 0.9
      color3f[] primvars:displayColor = [(0.2, 0.5, 0.9)]
    }
  }
}
""")
    s["geomsubset_materials"] = stage(
        material("Red", ["color3f inputs:diffuseColor = (0.9, 0.15, 0.1)"])
        + material("Blue", ["color3f inputs:diffuseColor = (0.1, 0.3, 0.9)",
                            "float inputs:metallic = 0.6", "float inputs:roughness = 0.35"])
        + """def Mesh "Strip" {
  point3f[] points = [(-2, -1, 0), (0, -1, 0), (2, -1, 0), (-2, 1, 0), (0, 1, 0), (2, 1, 0)]
  int[] faceVertexCounts = [4, 4]
  int[] faceVertexIndices = [0, 1, 4, 3, 1, 2, 5, 4]
  uniform token subdivisionScheme = "none"
  uniform token subsetFamily:materialBind:familyType = "partition"
  def GeomSubset "Left" (
    prepend apiSchemas = ["MaterialBindingAPI"]
  ) {
    uniform token elementType = "face"
    uniform token familyName = "materialBind"
    int[] indices = [0]
    rel material:binding = </Red>
  }
  def GeomSubset "Right" (
    prepend apiSchemas = ["MaterialBindingAPI"]
  ) {
    uniform token elementType = "face"
    uniform token familyName = "materialBind"
    int[] indices = [1]
    rel material:binding = </Blue>
  }
}
""")
    s["backface_single_double"] = stage("""def Mesh "Single" {
  point3f[] points = [(-2.2, -1, 0), (-0.2, -1, 0), (-0.2, 1, 0), (-2.2, 1, 0)]
  int[] faceVertexCounts = [4]
  int[] faceVertexIndices = [0, 3, 2, 1]
  uniform token subdivisionScheme = "none"
  color3f[] primvars:displayColor = [(0.9, 0.9, 0.2)]
}
def Mesh "Double" {
  point3f[] points = [(0.2, -1, 0), (2.2, -1, 0), (2.2, 1, 0), (0.2, 1, 0)]
  int[] faceVertexCounts = [4]
  int[] faceVertexIndices = [0, 3, 2, 1]
  uniform token subdivisionScheme = "none"
  uniform bool doubleSided = 1
  color3f[] primvars:displayColor = [(0.2, 0.9, 0.9)]
}
""")

    # --- cameras ---------------------------------------------------------
    s["camera_ortho"] = stage("""def Camera "main_cam" {
  token projection = "orthographic"
  float horizontalAperture = 60
  float verticalAperture = 40
  float2 clippingRange = (0.1, 50)
  matrix4d xformOp:transform = ( (0.866, 0, -0.5, 0), (0, 1, 0, 0), (0.5, 0, 0.866, 0), (2.5, 0.5, 4.33, 1) )
  uniform token[] xformOpOrder = ["xformOp:transform"]
}
""" + sphere("A", x=-1.2) + 'def Cube "B" {\n  double3 xformOp:translate = (1.2, 0, -0.5)\n  uniform token[] xformOpOrder = ["xformOp:translate"]\n}\n')
    s["camera_lens_shift"] = stage("""def Camera "main_cam" {
  float focalLength = 28
  float horizontalAperture = 36
  float verticalAperture = 24
  float horizontalApertureOffset = 4
  float verticalApertureOffset = -2
  float2 clippingRange = (0.1, 100)
  double3 xformOp:translate = (0, 0.5, 7)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
""" + sphere("A", x=-1.2) + sphere("B", r=0.6, x=1.4, y=0.6, z=-1))

    # --- lights ----------------------------------------------------------
    preview_ball = material("M", ["color3f inputs:diffuseColor = (0.7, 0.7, 0.7)",
                                  "float inputs:roughness = 0.35"]) + sphere(
        extra='').replace('def Sphere "Ball" {', 'def Sphere "Ball" (\n  prepend apiSchemas = ["MaterialBindingAPI"]\n) {\n  rel material:binding = </M>')
    s["light_sphere"] = stage(preview_ball + """def SphereLight "Key" {
  float inputs:intensity = 30
  float inputs:radius = 0.2
  color3f inputs:color = (1, 0.85, 0.7)
  double3 xformOp:translate = (2, 2, 2)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
""")
    s["light_rect"] = stage(preview_ball + """def RectLight "Panel" {
  float inputs:intensity = 8
  float inputs:width = 1.5
  float inputs:height = 1
  double3 xformOp:translate = (-2, 1, 2.5)
  float3 xformOp:rotateXYZ = (-15, -40, 0)
  uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateXYZ"]
}
""")
    s["light_distant_strong"] = stage(preview_ball + """def DistantLight "Sun" {
  float inputs:intensity = 30000
  float3 xformOp:rotateXYZ = (-40, 30, 0)
  uniform token[] xformOpOrder = ["xformOp:rotateXYZ"]
}
""")
    s["light_dome_texture_bound"] = stage(preview_ball + """def DomeLight "Dome" {
  float inputs:intensity = 0.8
  color3f inputs:color = (1, 0.9, 0.8)
}
""")
    return s


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    (out / "scenes").mkdir(parents=True, exist_ok=True)
    textures(out / "scenes")
    for name, text in scenes().items():
        (out / "scenes" / f"{name}.usda").write_text(text)
    print(f"wrote {len(scenes())} scenes to {out / 'scenes'}")


if __name__ == "__main__":
    main()
