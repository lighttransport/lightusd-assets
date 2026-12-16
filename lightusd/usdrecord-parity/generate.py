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
    # Lat-long sky for a textured dome: warm horizon band, blue zenith, dark ground.
    def sky(x, y):
        v = y / 31.0
        if v < 0.5:
            k = v / 0.5
            return (int(60 + 180 * k), int(110 + 110 * k), int(220 - 40 * k))
        k = (v - 0.5) / 0.5
        return (int(90 - 60 * k), int(70 - 45 * k), int(50 - 30 * k))
    write_png(t / "sky_latlong.png", 64, 32, sky)


# --------------------------------------------------------------------------
# scene helpers

HEADER = '#usda 1.0\n(\n  upAxis = "{up}"\n  metersPerUnit = 1\n)\n'


def stage(body, up="Y", complexity=None):
    head = HEADER.format(up=up)
    if complexity:
        # usdrecord draws curves as 1-pixel lines and points as pixels at the
        # default (low) complexity; ask the harness for refined drawing.
        head = head.replace(")\n", "  customLayerData = {\n    string usdrecordParityComplexity = \"%s\"\n  }\n)\n" % complexity, 1)
    return head + body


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
    # --- time samples / animation (usdrecord renders the earliest time
    # unless --frames is given; the harness passes the scene's timeCode) ---
    timed = '(\n  upAxis = "Y"\n  metersPerUnit = 1\n  startTimeCode = 1\n  endTimeCode = 24\n  customLayerData = {\n    double usdrecordParityFrame = 12\n  }\n)\n'
    s["anim_xform_timesamples"] = HEADER.split("(")[0] + timed + """def Sphere "Ball" {
  double radius = 0.6
  double3 xformOp:translate.timeSamples = {1: (-2, 0, 0), 12: (0, 1, 0), 24: (2, 0, 0)}
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
def Cube "Box" {
  double size = 1
  float3 xformOp:rotateXYZ.timeSamples = {1: (0, 0, 0), 24: (0, 90, 45)}
  double3 xformOp:translate = (0, -1.2, 0)
  uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateXYZ"]
}
def Sphere "Anchor" {
  double radius = 0.2
  double3 xformOp:translate = (0, 2.2, 0)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
"""
    s["anim_points_color_timesamples"] = HEADER.split("(")[0] + timed + """def Mesh "Wave" {
  int[] faceVertexCounts = [4, 4, 4]
  int[] faceVertexIndices = [0, 1, 5, 4, 1, 2, 6, 5, 2, 3, 7, 6]
  uniform token subdivisionScheme = "none"
  point3f[] points.timeSamples = {
    1: [(-3, -1, 0), (-1, -1, 0), (1, -1, 0), (3, -1, 0), (-3, 1, 0), (-1, 1, 0), (1, 1, 0), (3, 1, 0)],
    24: [(-3, -1, 0), (-1, -1, 1), (1, -1, -1), (3, -1, 0), (-3, 1, 0), (-1, 1.5, 1), (1, 1.5, -1), (3, 1, 0)]
  }
  color3f[] primvars:displayColor.timeSamples = {1: [(0.9, 0.2, 0.2)], 24: [(0.2, 0.4, 0.9)]}
  uniform bool doubleSided = 1
}
"""
    s["anim_visibility_timesamples"] = HEADER.split("(")[0] + timed + """def Sphere "Blink" {
  token visibility.timeSamples = {1: "invisible", 10: "inherited"}
  double3 xformOp:translate = (-1.2, 0, 0)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
def Cube "Stay" {
  double3 xformOp:translate = (1.2, 0, 0)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
"""
    # A 3-ring square column (outward winding): ring 0 -> joint 0,
    # ring 1 -> 50/50, ring 2 -> joint 1.
    h = 0.3
    pts, counts, idx, ji, jw = [], [], [], [], []
    for r in range(3):
        for (x, z) in ((-h, h), (h, h), (h, -h), (-h, -h)):
            pts.append(f"({x}, {r}, {z})")
            ji += [0, 1] if r < 2 else [1, 0]
            jw += [1, 0] if r == 0 else ([0.5, 0.5] if r == 1 else [1, 0])
    for r in range(2):
        for i0 in range(4):
            i1 = (i0 + 1) % 4
            counts.append(4)
            idx += [r * 4 + i0, r * 4 + i1, (r + 1) * 4 + i1, (r + 1) * 4 + i0]
    counts += [4, 4]
    idx += [3, 2, 1, 0, 8, 9, 10, 11]
    j2 = lambda v: "[" + ", ".join(map(str, v)) + "]"
    skel_mesh = f"""    def Mesh "Arm" (
      prepend apiSchemas = ["SkelBindingAPI"]
    ) {{
      int[] faceVertexCounts = {j2(counts)}
      int[] faceVertexIndices = {j2(idx)}
      point3f[] points = [{", ".join(pts)}]
      uniform token subdivisionScheme = "none"
      color3f[] primvars:displayColor = [(0.8, 0.6, 0.4)]
      int[] primvars:skel:jointIndices = {j2(ji)} (
        elementSize = 2
        interpolation = "vertex"
      )
      float[] primvars:skel:jointWeights = {j2(jw)} (
        elementSize = 2
        interpolation = "vertex"
      )
      matrix4d primvars:skel:geomBindTransform = ( (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1) )
      rel skel:skeleton = </Rig/Skel>
    }}
"""
    s["anim_skel_bend"] = HEADER.split("(")[0] + timed + """def Camera "main_cam" {
  float focalLength = 35
  float horizontalAperture = 36
  float verticalAperture = 24
  float2 clippingRange = (0.1, 100)
  double3 xformOp:translate = (0, 1.2, 7)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
def SkelRoot "Rig" {
  def Skeleton "Skel" (
    prepend apiSchemas = ["SkelBindingAPI"]
  ) {
    uniform token[] joints = ["Root", "Root/Tip"]
    uniform matrix4d[] bindTransforms = [( (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1) ), ( (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 1, 0, 1) )]
    uniform matrix4d[] restTransforms = [( (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1) ), ( (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 1, 0, 1) )]
    rel skel:animationSource = </Rig/Skel/Anim>
    def SkelAnimation "Anim" {
      uniform token[] joints = ["Root", "Root/Tip"]
      float3[] translations = [(0, 0, 0), (0, 1, 0)]
      quatf[] rotations.timeSamples = {
        1: [(1, 0, 0, 0), (1, 0, 0, 0)],
        24: [(0.9659, 0, 0, 0.2588), (0.7071, 0, 0, 0.7071)]
      }
      half3[] scales = [(1, 1, 1), (1, 1, 1)]
    }
  }
""" + skel_mesh + "}\n"

    # --- curves / points --------------------------------------------------
    s["curves_linear_widths"] = stage("""def BasisCurves "Hair" {
  uniform token type = "linear"
  int[] curveVertexCounts = [3, 3, 3]
  point3f[] points = [(-1.5, -1, 0), (-1.2, 0, 0.2), (-1.5, 1, 0), (0, -1, 0), (0.3, 0, 0.2), (0, 1, 0), (1.5, -1, 0), (1.8, 0, 0.2), (1.5, 1, 0)]
  float[] widths = [0.15, 0.1, 0.05, 0.15, 0.1, 0.05, 0.15, 0.1, 0.05] (interpolation = "vertex")
  color3f[] primvars:displayColor = [(0.9, 0.3, 0.2), (0.2, 0.9, 0.3), (0.2, 0.3, 0.9)] (interpolation = "uniform")
}
""", complexity="medium")
    s["curves_cubic_bspline"] = stage("""def BasisCurves "Strand" {
  uniform token type = "cubic"
  uniform token basis = "bspline"
  uniform token wrap = "nonperiodic"
  int[] curveVertexCounts = [6]
  point3f[] points = [(-2, -1, 0), (-1.5, 1, 0), (-0.5, -1, 0), (0.5, 1, 0), (1.5, -1, 0), (2, 1, 0)]
  float[] widths = [0.12] (interpolation = "constant")
  color3f[] primvars:displayColor = [(0.95, 0.75, 0.2)]
}
""", complexity="medium")
    s["points_widths"] = stage("""def Points "Dots" {
  point3f[] points = [(-1.5, -1, 0), (0, -1, 0), (1.5, -1, 0), (-1.5, 0.5, 0), (0, 0.5, 0.5), (1.5, 0.5, 0), (0, 1.6, 0)]
  float[] widths = [0.3, 0.5, 0.7, 0.4, 0.6, 0.8, 0.5] (interpolation = "vertex")
  color3f[] primvars:displayColor = [(0.9, 0.2, 0.2), (0.2, 0.9, 0.2), (0.2, 0.2, 0.9), (0.9, 0.9, 0.2), (0.2, 0.9, 0.9), (0.9, 0.2, 0.9), (0.9, 0.9, 0.9)] (interpolation = "vertex")
}
""", complexity="medium")

    # --- MaterialX ---------------------------------------------------------
    def mtlx_mat(name, inputs):
        body = "\n".join("      " + l for l in inputs)
        return f"""def Material "{name}" {{
    token outputs:mtlx:surface.connect = </{name}/SS.outputs:out>
    def Shader "SS" {{
      uniform token info:id = "ND_standard_surface_surfaceshader"
{body}
      token outputs:out
    }}
}}
"""
    ball = lambda n, m, x: sphere(n, r=0.8, x=x).replace(
        f'def Sphere "{n}" {{', f'def Sphere "{n}" (\n  prepend apiSchemas = ["MaterialBindingAPI"]\n) {{\n  rel material:binding = </{m}>')
    s["mtlx_standard_surface"] = stage(
        mtlx_mat("Diffuse", ["float inputs:base = 1", "color3f inputs:base_color = (0.8, 0.3, 0.2)",
                             "float inputs:specular = 0"])
        + mtlx_mat("Metal", ["float inputs:base = 1", "color3f inputs:base_color = (0.9, 0.8, 0.5)",
                             "float inputs:metalness = 1", "float inputs:specular_roughness = 0.3"])
        + mtlx_mat("Plastic", ["color3f inputs:base_color = (0.2, 0.4, 0.9)",
                               "float inputs:specular_roughness = 0.2", "float inputs:coat = 0.5"])
        + ball("A", "Diffuse", -1.8) + ball("B", "Metal", 0) + ball("C", "Plastic", 1.8))
    # Full coat over three bases: standard_surface has no coat darkening
    # (an OpenPBR input), so the base must stay as bright as uncoated.
    s["mtlx_standard_surface_coat"] = stage(
        mtlx_mat("CoatBlue", ["color3f inputs:base_color = (0.2, 0.4, 0.9)",
                              "float inputs:specular_roughness = 0.2", "float inputs:coat = 1"])
        + mtlx_mat("CoatRed", ["color3f inputs:base_color = (0.8, 0.25, 0.15)",
                               "float inputs:coat = 1", "float inputs:coat_roughness = 0.3"])
        + mtlx_mat("CoatTint", ["color3f inputs:base_color = (0.7, 0.7, 0.7)",
                                "float inputs:coat = 1", "color3f inputs:coat_color = (0.9, 0.8, 0.5)"])
        + ball("A", "CoatBlue", -1.8) + ball("B", "CoatRed", 0) + ball("C", "CoatTint", 1.8))
    s["mtlx_standard_surface_texture"] = stage("""def Material "Tex" {
    token outputs:mtlx:surface.connect = </Tex/SS.outputs:out>
    def Shader "SS" {
      uniform token info:id = "ND_standard_surface_surfaceshader"
      color3f inputs:base_color.connect = </Tex/Img.outputs:out>
      float inputs:specular_roughness = 0.6
      token outputs:out
    }
    def Shader "Img" {
      uniform token info:id = "ND_image_color3"
      asset inputs:file = @./textures/checker.png@
      color3f outputs:out
    }
}
""" + quad("Card", "Tex"))

    # --- round 4: shading graph, lights, mesh topology, composition --------
    s["tex_transform2d"] = stage(
        material("M", ['color3f inputs:diffuseColor.connect = </M/Tex.outputs:rgb>'],
                 """    def Shader "Xf" {
      uniform token info:id = "UsdTransform2d"
      float2 inputs:in.connect = </M/St.outputs:result>
      float inputs:rotation = 30
      float2 inputs:scale = (2, 1.5)
      float2 inputs:translation = (0.1, 0.2)
      float2 outputs:result
    }
""" + texture("Tex", "M", "./textures/checker.png", [("rgb", "float3")]).replace(
                     "</M/St.outputs:result>", "</M/Xf.outputs:result>"))
        + quad("Card", "M"))
    s["primvar_reader_color"] = stage(
        material("M", ['color3f inputs:diffuseColor.connect = </M/Pv.outputs:result>'],
                 """    def Shader "Pv" {
      uniform token info:id = "UsdPrimvarReader_float3"
      string inputs:varname = "tint"
      float3 inputs:fallback = (1, 0, 1)
      float3 outputs:result
    }
""") + quad("Card", "M").replace(
            "  uniform token subdivisionScheme",
            '  color3f[] primvars:tint = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0)] (interpolation = "vertex")\n  uniform token subdivisionScheme'))
    # The reader lives in a NodeGraph: diffuseColor -> graph output -> reader.
    s["primvar_reader_nodegraph"] = stage(
        material("M", ['color3f inputs:diffuseColor.connect = </M/G.outputs:tint>'],
                 """    def NodeGraph "G" {
      color3f outputs:tint.connect = </M/G/Pv.outputs:result>
      def Shader "Pv" {
        uniform token info:id = "UsdPrimvarReader_float3"
        string inputs:varname = "tint"
        float3 inputs:fallback = (1, 0, 1)
        float3 outputs:result
      }
    }
""") + quad("Card", "M").replace(
            "  uniform token subdivisionScheme",
            '  color3f[] primvars:tint = [(0, 1, 1), (1, 0.5, 0), (0.5, 0, 1), (0, 0.6, 0.2)] (interpolation = "vertex")\n  uniform token subdivisionScheme'))
    s["normals_facevarying_authored"] = stage("""def Mesh "Bent" {
  point3f[] points = [(-2, -1, 0), (0, -1, 0.8), (2, -1, 0), (-2, 1, 0), (0, 1, 0.8), (2, 1, 0)]
  int[] faceVertexCounts = [4, 4]
  int[] faceVertexIndices = [0, 1, 4, 3, 1, 2, 5, 4]
  normal3f[] normals = [(-0.37, 0, 0.93), (0, 0, 1), (0, 0, 1), (-0.37, 0, 0.93), (0, 0, 1), (0.37, 0, 0.93), (0.37, 0, 0.93), (0, 0, 1)] (interpolation = "faceVarying")
  uniform token subdivisionScheme = "none"
  color3f[] primvars:displayColor = [(0.7, 0.7, 0.75)]
}
""")
    s["orientation_lefthanded"] = stage("""def Mesh "Left" {
  uniform token orientation = "leftHanded"
  point3f[] points = [(-2.2, -1, 0), (-0.2, -1, 0), (-0.2, 1, 0), (-2.2, 1, 0)]
  int[] faceVertexCounts = [4]
  int[] faceVertexIndices = [0, 3, 2, 1]
  uniform token subdivisionScheme = "none"
  color3f[] primvars:displayColor = [(0.9, 0.5, 0.2)]
}
def Mesh "Right" {
  point3f[] points = [(0.2, -1, 0), (2.2, -1, 0), (2.2, 1, 0), (0.2, 1, 0)]
  int[] faceVertexCounts = [4]
  int[] faceVertexIndices = [0, 1, 2, 3]
  uniform token subdivisionScheme = "none"
  color3f[] primvars:displayColor = [(0.2, 0.5, 0.9)]
}
""")
    s["negative_scale_mirror"] = stage("""def Xform "Mirror" {
  double3 xformOp:scale = (-1, 1, 1)
  uniform token[] xformOpOrder = ["xformOp:scale"]
  def Mesh "Wedge" {
    point3f[] points = [(0.3, -1, 0), (2, -1, 0), (2, 1, 0.6), (0.3, 1, 0)]
    int[] faceVertexCounts = [4]
    int[] faceVertexIndices = [0, 1, 2, 3]
    uniform token subdivisionScheme = "none"
    color3f[] primvars:displayColor = [(0.3, 0.8, 0.4)]
  }
}
def Mesh "Original" {
  point3f[] points = [(0.3, -1, 0), (2, -1, 0), (2, 1, 0.6), (0.3, 1, 0)]
  int[] faceVertexCounts = [4]
  int[] faceVertexIndices = [0, 1, 2, 3]
  uniform token subdivisionScheme = "none"
  color3f[] primvars:displayColor = [(0.8, 0.3, 0.4)]
}
""")
    s["mesh_holes"] = stage("""def Mesh "Grid" {
  point3f[] points = [(-1.5, -1.5, 0), (0, -1.5, 0), (1.5, -1.5, 0), (-1.5, 0, 0), (0, 0, 0), (1.5, 0, 0), (-1.5, 1.5, 0), (0, 1.5, 0), (1.5, 1.5, 0)]
  int[] faceVertexCounts = [4, 4, 4, 4]
  int[] faceVertexIndices = [0, 1, 4, 3, 1, 2, 5, 4, 3, 4, 7, 6, 4, 5, 8, 7]
  int[] holeIndices = [1, 2]
  uniform token subdivisionScheme = "none"
  color3f[] primvars:displayColor = [(0.6, 0.6, 0.9)]
}
""")
    s["reset_xform_stack"] = stage("""def Xform "Parent" {
  double3 xformOp:translate = (5, 3, 0)
  uniform token[] xformOpOrder = ["xformOp:translate"]
  def Sphere "Reset" {
    double3 xformOp:translate = (-1.2, 0, 0)
    uniform token[] xformOpOrder = ["!resetXformStack!", "xformOp:translate"]
  }
}
def Cube "Anchor" {
  double3 xformOp:translate = (1.2, 0, 0)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
""")
    s["composition_refs_variants"] = stage("""def Xform "Asset" (
  variants = {
    string shape = "box"
  }
  prepend variantSets = "shape"
) {
  variantSet "shape" = {
    "ball" {
      def Sphere "Geo" {
        color3f[] primvars:displayColor = [(0.9, 0.3, 0.3)]
      }
    }
    "box" {
      def Cube "Geo" {
        color3f[] primvars:displayColor = [(0.3, 0.3, 0.9)]
      }
    }
  }
}
def Xform "RefA" (
  prepend references = </Asset>
) {
  double3 xformOp:translate = (-1.5, 0, 0)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
def Xform "RefB" (
  prepend references = </Asset>
  variants = {
    string shape = "ball"
  }
) {
  double3 xformOp:translate = (1.5, 0, 0)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
""").replace('def Xform "Asset"', 'over Xform "Asset"').replace('over Xform "Asset"', 'class Xform "Asset"')
    s["light_disk"] = stage(preview_ball + """def DiskLight "Disk" {
  float inputs:intensity = 15
  float inputs:radius = 0.5
  double3 xformOp:translate = (0, 2.5, 1.5)
  float3 xformOp:rotateXYZ = (-60, 0, 0)
  uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateXYZ"]
}
""")
    s["light_cylinder"] = stage(preview_ball + """def CylinderLight "Tube" {
  float inputs:intensity = 10
  float inputs:length = 2
  float inputs:radius = 0.1
  double3 xformOp:translate = (0, 2, 1.5)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
""")
    s["light_spot_shaping"] = stage(preview_ball + """def SphereLight "Spot" (
  prepend apiSchemas = ["ShapingAPI"]
) {
  float inputs:intensity = 60
  float inputs:radius = 0.05
  float inputs:shaping:cone:angle = 20
  float inputs:shaping:cone:softness = 0.2
  double3 xformOp:translate = (0, 0, 4)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
""")
    # Storm applies ShapingAPI (cone cutoff, focus exponent) to rect/disk only.
    s["light_rect_shaping"] = stage(preview_ball.replace('double radius = 1', 'double radius = 1.4') + """def RectLight "Spot" (
  prepend apiSchemas = ["ShapingAPI"]
) {
  float inputs:intensity = 300
  float inputs:width = 0.5
  float inputs:height = 0.5
  float inputs:shaping:cone:angle = 12
  float inputs:shaping:focus = 4
  double3 xformOp:translate = (0.4, 0.3, 4)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
""")
    s["light_temperature_exposure"] = stage(preview_ball + """def SphereLight "Warm" {
  float inputs:intensity = 4
  float inputs:exposure = 2
  bool inputs:enableColorTemperature = 1
  float inputs:colorTemperature = 3000
  float inputs:radius = 0.2
  double3 xformOp:translate = (-2, 1.5, 2)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
def SphereLight "Cool" {
  float inputs:intensity = 15
  bool inputs:normalize = 1
  float inputs:radius = 0.3
  color3f inputs:color = (0.6, 0.8, 1)
  double3 xformOp:translate = (2, 1.5, 2)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
""")
    s["preview_ior_specular_color"] = stage(
        material("A", ["color3f inputs:diffuseColor = (0.1, 0.1, 0.1)",
                       "float inputs:ior = 2.4", "float inputs:roughness = 0.15"])
        + material("B", ["color3f inputs:diffuseColor = (0.2, 0.2, 0.2)",
                         "int inputs:useSpecularWorkflow = 1",
                         "color3f inputs:specularColor = (0.9, 0.5, 0.1)",
                         "float inputs:roughness = 0.3"])
        + sphere("Left", r=0.9, x=-1.1).replace('def Sphere "Left" {', 'def Sphere "Left" (\n  prepend apiSchemas = ["MaterialBindingAPI"]\n) {\n  rel material:binding = </A>')
        + sphere("Right", r=0.9, x=1.1).replace('def Sphere "Right" {', 'def Sphere "Right" (\n  prepend apiSchemas = ["MaterialBindingAPI"]\n) {\n  rel material:binding = </B>'))

    # --- harder combinations ---------------------------------------------
    def card(name, mat, rx=0, ry=0, x=0, y=0, z=0, sc=1, uv=1):
        q = quad(name + "Q", mat, s=uv)
        return (f'def Xform "{name}" {{\n'
                f'  double3 xformOp:translate = ({x}, {y}, {z})\n'
                f'  float3 xformOp:rotateXYZ = ({rx}, {ry}, 0)\n'
                f'  double3 xformOp:scale = ({sc}, {sc}, {sc})\n'
                f'  uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateXYZ", "xformOp:scale"]\n'
                + "\n".join("  " + l for l in q.splitlines()) + "\n}\n")

    def ball(name, mat, r=1, x=0, y=0, z=0):
        return sphere(name, r=r, x=x, y=y, z=z).replace(
            f'def Sphere "{name}" {{',
            f'def Sphere "{name}" (\n  prepend apiSchemas = ["MaterialBindingAPI"]\n) {{\n  rel material:binding = </{mat}>')

    key = """def SphereLight "Key" {
  float inputs:intensity = 40
  float inputs:radius = 0.25
  double3 xformOp:translate = (2.5, 2.5, 3)
  uniform token[] xformOpOrder = ["xformOp:translate"]
}
"""
    # Every UsdPreviewSurface texture input at once on a tilted card, lit by a key.
    s["combo_pbr_textured_lit"] = stage(
        material("M", ["color3f inputs:diffuseColor.connect = </M/Col.outputs:rgb>",
                       "float inputs:roughness.connect = </M/RM.outputs:r>",
                       "float inputs:metallic.connect = </M/RM.outputs:g>",
                       "normal3f inputs:normal.connect = </M/Nrm.outputs:rgb>"],
                 texture("Col", "M", "./textures/checker.png", [("rgb", "float3")])
                 + texture("RM", "M", "./textures/rough_metal.png", [("r", "float"), ("g", "float")],
                           ['token inputs:sourceColorSpace = "raw"'])
                 + texture("Nrm", "M", "./textures/bumps_normal.png", [("rgb", "float3")],
                           ['token inputs:sourceColorSpace = "raw"',
                            "float4 inputs:scale = (2, 2, 2, 1)",
                            "float4 inputs:bias = (-1, -1, -1, 0)"]))
        + card("Card", "M", rx=-25, ry=20, sc=1.3) + key)
    # Normal map under an off-axis rect light (the camera light alone hides tilt).
    s["tex_normal_map_rect_light"] = stage(
        material("M", ["color3f inputs:diffuseColor = (0.75, 0.75, 0.75)",
                       "float inputs:roughness = 0.3",
                       "normal3f inputs:normal.connect = </M/Nrm.outputs:rgb>"],
                 texture("Nrm", "M", "./textures/bumps_normal.png", [("rgb", "float3")],
                         ['token inputs:sourceColorSpace = "raw"',
                          'token inputs:wrapS = "repeat"', 'token inputs:wrapT = "repeat"',
                          "float4 inputs:scale = (2, 2, 2, 1)",
                          "float4 inputs:bias = (-1, -1, -1, 0)"]))
        + card("Card", "M", sc=1.4, uv=2) + """def RectLight "Panel" {
  float inputs:intensity = 12
  float inputs:width = 1.2
  float inputs:height = 0.8
  double3 xformOp:translate = (-2.5, 1.5, 2)
  float3 xformOp:rotateXYZ = (-25, -50, 0)
  uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateXYZ"]
}
""")
    # Texture alpha blended (no threshold) over an opaque textured card.
    s["opacity_texture_blend"] = stage(
        material("Back", ["color3f inputs:diffuseColor.connect = </Back/Tex.outputs:rgb>"],
                 texture("Tex", "Back", "./textures/checker.png", [("rgb", "float3")]))
        + material("Glass", ['color3f inputs:diffuseColor.connect = </Glass/Tex.outputs:rgb>',
                             "float inputs:opacity.connect = </Glass/Tex.outputs:a>"],
                   texture("Tex", "Glass", "./textures/disc_rgba.png",
                           [("rgb", "float3"), ("a", "float")]))
        + quad("Behind", "Back", z=-0.5) + quad("Front", "Glass", x=0.3, y=0.2, z=0.4))
    # Cutout plus normal map on the same surface.
    s["opacity_cutout_normal_map"] = stage(
        material("Back", ["color3f inputs:diffuseColor = (0.2, 0.3, 0.8)"])
        + material("Cut", ['color3f inputs:diffuseColor = (0.9, 0.75, 0.3)',
                           "float inputs:opacity.connect = </Cut/A.outputs:a>",
                           "float inputs:opacityThreshold = 0.5",
                           "float inputs:roughness = 0.35",
                           "normal3f inputs:normal.connect = </Cut/Nrm.outputs:rgb>"],
                   texture("A", "Cut", "./textures/disc_rgba.png", [("a", "float")])
                   + texture("Nrm", "Cut", "./textures/bumps_normal.png", [("rgb", "float3")],
                             ['token inputs:sourceColorSpace = "raw"',
                              "float4 inputs:scale = (2, 2, 2, 1)",
                              "float4 inputs:bias = (-1, -1, -1, 0)"]))
        + quad("Behind", "Back", z=-0.5) + card("Leaf", "Cut", ry=25, z=0.3) + key)
    # Emissive next to lit diffuse, with a distant light.
    s["emissive_with_lights"] = stage(
        material("Glow", ["color3f inputs:diffuseColor = (0.1, 0.1, 0.1)",
                          "color3f inputs:emissiveColor = (1.5, 0.6, 0.2)"])
        + material("Matte", ["color3f inputs:diffuseColor = (0.6, 0.65, 0.7)",
                             "float inputs:roughness = 0.8"])
        + ball("Lamp", "Glow", r=0.6, x=-1.1) + ball("Rock", "Matte", r=0.9, x=1.0)
        + """def DistantLight "Sun" {
  float inputs:intensity = 2.5
  float3 xformOp:rotateXYZ = (-40, -30, 0)
  uniform token[] xformOpOrder = ["xformOp:rotateXYZ"]
}
""")
    # Roughness sweep on metal and dielectric rows under one small key light.
    sweep = ""
    for i, r in enumerate((0.05, 0.25, 0.5, 0.75, 1.0)):
        sweep += material(f"Met{i}", ["color3f inputs:diffuseColor = (0.95, 0.75, 0.45)",
                                      "float inputs:metallic = 1", f"float inputs:roughness = {r}"])
        sweep += material(f"Die{i}", ["color3f inputs:diffuseColor = (0.2, 0.35, 0.8)",
                                      f"float inputs:roughness = {r}"])
        sweep += ball(f"M{i}", f"Met{i}", r=0.38, x=-1.8 + 0.9 * i, y=0.5)
        sweep += ball(f"D{i}", f"Die{i}", r=0.38, x=-1.8 + 0.9 * i, y=-0.5)
    s["roughness_sweep_key"] = stage(sweep + key)
    # Mixed light rig: sphere + rect + distant + dome on three materials.
    s["multi_light_rig"] = stage(
        material("A", ["color3f inputs:diffuseColor = (0.8, 0.8, 0.8)", "float inputs:roughness = 0.5"])
        + material("B", ["color3f inputs:diffuseColor = (0.9, 0.6, 0.3)", "float inputs:metallic = 1",
                         "float inputs:roughness = 0.3"])
        + material("C", ["color3f inputs:diffuseColor = (0.2, 0.6, 0.3)", "float inputs:clearcoat = 1",
                         "float inputs:clearcoatRoughness = 0.05", "float inputs:roughness = 0.6"])
        + ball("A0", "A", r=0.7, x=-1.6) + ball("B0", "B", r=0.7) + ball("C0", "C", r=0.7, x=1.6)
        + key + """def RectLight "Fill" {
  float inputs:intensity = 5
  float inputs:width = 2
  float inputs:height = 1
  color3f inputs:color = (0.7, 0.8, 1)
  double3 xformOp:translate = (-3, 0.5, 2)
  float3 xformOp:rotateXYZ = (0, -55, 0)
  uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateXYZ"]
}
def DistantLight "Rim" {
  float inputs:intensity = 1.5
  color3f inputs:color = (1, 0.9, 0.75)
  float3 xformOp:rotateXYZ = (-20, 160, 0)
  uniform token[] xformOpOrder = ["xformOp:rotateXYZ"]
}
def DomeLight "Amb" {
  float inputs:intensity = 0.25
}
""")
    # Dome with a lat-long texture lighting rough and smooth spheres.
    s["dome_texture_latlong"] = stage(
        material("Rough", ["color3f inputs:diffuseColor = (0.8, 0.8, 0.8)", "float inputs:roughness = 0.9"])
        + material("Shiny", ["color3f inputs:diffuseColor = (0.9, 0.9, 0.9)", "float inputs:metallic = 1",
                             "float inputs:roughness = 0.15"])
        + ball("R", "Rough", r=0.9, x=-1.0) + ball("S", "Shiny", r=0.9, x=1.0)
        + """def DomeLight "Sky" {
  float inputs:intensity = 1
  asset inputs:texture:file = @./textures/sky_latlong.png@
  token inputs:texture:format = "latlong"
}
""")
    # Spot shaping and softness cast on a floor, so the cone edge is visible.
    s["spot_cone_on_floor"] = stage(
        material("Floor", ["color3f inputs:diffuseColor = (0.7, 0.7, 0.7)", "float inputs:roughness = 0.7"])
        + card("Ground", "Floor", rx=-70, y=-0.6, sc=2.5) + """def SphereLight "Spot" (
  prepend apiSchemas = ["ShapingAPI"]
) {
  float inputs:intensity = 60
  float inputs:radius = 0.05
  float inputs:shaping:cone:angle = 25
  float inputs:shaping:cone:softness = 0.3
  float inputs:shaping:focus = 2
  double3 xformOp:translate = (0, 2.5, 0.5)
  float3 xformOp:rotateXYZ = (-80, 0, 0)
  uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateXYZ"]
}
""")
    # Clamp and black wrap with UVs outside [0, 1], sRGB checker, on a tilted card.
    s["tex_wrap_clamp_black"] = stage(
        material("M", ["color3f inputs:diffuseColor.connect = </M/Tex.outputs:rgb>"],
                 texture("Tex", "M", "./textures/checker.png", [("rgb", "float3")],
                         ['token inputs:wrapS = "clamp"', 'token inputs:wrapT = "black"',
                          "float4 inputs:fallback = (1, 0, 1, 1)"]))
        + card("Card", "M", rx=-15, ry=15, sc=1.3, uv=2))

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
