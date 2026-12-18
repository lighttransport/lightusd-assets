"""Colorimetry on the 380-780 nm, 5 nm grid: CIE 1931 2 degree observer and CIE illuminants read from
LightRT (spectral_tables.inc, spectral_illuminants.inc), CIE Lab relative to the illuminant's white,
CIEDE2000 (as in materialx-conformance scripts/spectral-basis-sweep.py)."""
import math, pathlib, re
import numpy as np

NM = np.arange(380.0, 781.0, 5.0)

def load(mtlxrender):
    d = pathlib.Path(mtlxrender)
    t = (d / "spectral_tables.inc").read_text()
    cmf = np.array([[float(v.rstrip("f")) for v in row.split(",") if v.strip()] for row in
                    re.findall(r"\{([^{}]*)\}", t[t.index("SP_CMF[81][3]"):t.index("};", t.index("SP_CMF[81][3]"))])])
    ill = {}
    s = (d / "spectral_illuminants.inc").read_text()
    for name, body in re.findall(r"/\* (\w+) \*/\s*([^}]*)\}", s):
        ill[name] = np.array([float(v.rstrip("f")) for v in body.split(",") if v.strip()])
    return cmf, ill

class Obs:
    def __init__(self, cmf, spd):
        self.cmf, self.spd = cmf, spd
        self.k = 1.0 / (spd @ cmf[:, 1]); self.white = self.xyz(np.ones(len(NM)))
    def xyz(self, refl): return self.k * ((self.spd * refl) @ self.cmf)
    def lab(self, x):
        f = lambda t: np.where(t > 216 / 24389, np.cbrt(t), (24389 / 27 * t + 16) / 116)
        fx, fy, fz = (f(x[c] / self.white[c]) for c in range(3))
        return np.array([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)])

M_XYZ_TO_RGB = np.array([[3.2404542, -1.5371385, -0.4985314], [-0.9692660, 1.8760108, 0.0415560], [0.0556434, -0.2040259, 1.0572252]])

def de2000(a, b):
    L1, a1, b1 = a; L2, a2, b2 = b
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2); Cm = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7))); a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h = lambda y, x: (math.degrees(math.atan2(y, x)) % 360) if (x or y) else 0.0
    h1, h2 = h(b1, a1p), h(b2, a2p); dL, dC = L2 - L1, C2p - C1p
    if C1p * C2p == 0: dh = 0.0
    else:
        dh = h2 - h1; dh -= 360 if dh > 180 else (-360 if dh < -180 else 0)
    dH = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2))
    Lm, Cpm = (L1 + L2) / 2, (C1p + C2p) / 2
    if C1p * C2p == 0: hm = h1 + h2
    elif abs(h1 - h2) <= 180: hm = (h1 + h2) / 2
    else: hm = (h1 + h2 + (360 if h1 + h2 < 360 else -360)) / 2
    T = (1 - 0.17 * math.cos(math.radians(hm - 30)) + 0.24 * math.cos(math.radians(2 * hm))
         + 0.32 * math.cos(math.radians(3 * hm + 6)) - 0.20 * math.cos(math.radians(4 * hm - 63)))
    SL = 1 + 0.015 * (Lm - 50) ** 2 / math.sqrt(20 + (Lm - 50) ** 2); SC, SH = 1 + 0.045 * Cpm, 1 + 0.015 * Cpm * T
    RT = -2 * math.sqrt(Cpm ** 7 / (Cpm ** 7 + 25 ** 7)) * math.sin(math.radians(60 * math.exp(-(((hm - 275) / 25) ** 2))))
    return math.sqrt((dL / SL) ** 2 + (dC / SC) ** 2 + (dH / SH) ** 2 + RT * (dC / SC) * (dH / SH))
