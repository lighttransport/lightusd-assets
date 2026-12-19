"""Optical properties of the two-layer skin structure (units: cm^-1, cm, nm).

Sources (see ../README.md): hemoglobin molar extinction, S. Prahl (omlc.org), data/hemoglobin_summary.html;
melanin and baseline absorption power laws from S. L. Jacques, "Optical properties of biological tissues"
(1998/2013 reviews); scattering a*(lambda/500)^-b with the amplitudes below, which are modelling
assumptions in the range of the published dermis/epidermis reduced scattering, not measurements.
"""
import re, pathlib
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent.parent
WL = np.arange(380.0, 781.0, 20.0)          # sweep wavelengths [nm]


def _load_hb():
    rows = []
    for line in (HERE / "data" / "hemoglobin_summary.html").read_text().splitlines():
        m = re.match(r"^\s*(\d{3})\s+([\d.]+)\s+([\d.]+)\s*$", line)
        if m:
            rows.append([float(m.group(i)) for i in (1, 2, 3)])
    a = np.array(rows)
    return a[:, 0], a[:, 1], a[:, 2]


_HB = _load_hb()
HB_G_PER_L = 150.0       # whole blood, g Hb / litre
HB_MOLAR = 64500.0


def blood_mua(nm, sat):
    """Whole-blood absorption [cm^-1] at oxygen saturation `sat`."""
    hbo2 = np.interp(nm, _HB[0], _HB[1]); hb = np.interp(nm, _HB[0], _HB[2])
    return 2.303 * HB_G_PER_L / HB_MOLAR * (sat * hbo2 + (1.0 - sat) * hb)


def base_mua(nm):
    """Bloodless tissue (water, lipid, background) [cm^-1]."""
    return 7.84e8 * np.power(nm, -3.255)


def eumel_mua(nm):
    return 6.6e11 * np.power(nm, -3.33)


def pheomel_mua(nm):
    # flatter, weaker than eumelanin (assumption: ~1/3 at 500 nm, exponent -2.5)
    return (1.0 / 3.0) * eumel_mua(500.0) * np.power(nm / 500.0, -2.5)


def melanin_mua(nm, eu):
    return eu * eumel_mua(nm) + (1.0 - eu) * pheomel_mua(nm)


EPI_MUSP500, EPI_B = 55.0, 1.2
DER_MUSP500, DER_B = 46.0, 1.3


def epi_musp(nm): return EPI_MUSP500 * np.power(nm / 500.0, -EPI_B)
def der_musp(nm): return DER_MUSP500 * np.power(nm / 500.0, -DER_B)


def layers(nm, fm, eu, fb, sat):
    """(mua_e, musp_e, mua_d, musp_d) at wavelengths nm."""
    mua_e = fm * melanin_mua(nm, eu) + (1.0 - fm) * base_mua(nm)
    mua_d = fb * blood_mua(nm, sat) + (1.0 - fb) * base_mua(nm)
    return mua_e, epi_musp(nm) + 0 * nm, mua_d, der_musp(nm)


# ---- profile of Aliaga, Hery, Xia, "Estimation of Spectral Biophysical Skin Properties from Captured
# RGB Albedo" (arXiv:2201.10695, CGF 41(2) 2022), Sec. 3.1 and Table 2 ----
def paper_pheo_mua(nm): return 2.9e15 * np.power(nm, -4.75)
def paper_musp(nm, a=36.4, f_ray=0.48, b_mie=0.22):
    x = nm / 500.0
    return a * (f_ray * np.power(x, -4.0) + (1.0 - f_ray) * np.power(x, -b_mie))
def paper_g(nm): return 0.62 + nm * 0.29e-3


def layers_paper(nm, fm, eu, fb, sat):
    """Paper optics: same absorption mixing, its pheomelanin law, one scattering law for both layers,
    g(lambda). Bilirubin and beta-carotene are omitted (the paper gives concentrations, not spectra)."""
    mel = eu * eumel_mua(nm) + (1.0 - eu) * paper_pheo_mua(nm)
    mua_e = fm * mel + (1.0 - fm) * base_mua(nm)
    mua_d = fb * blood_mua(nm, sat) + (1.0 - fb) * base_mua(nm)
    s = paper_musp(nm)
    return mua_e, s, mua_d, s


def packaging(mua_bl, vd):
    """Pigment packaging of blood confined in vessels of diameter vd [cm] (Verkruysse et al. 1997, slab form):
    the effective absorption is mua_bl (1 - exp(-mua_bl vd)) / (mua_bl vd); vd = 0 is homogeneous blood."""
    if vd <= 0: return mua_bl
    x = mua_bl * vd
    return np.where(x > 1e-8, -np.expm1(-x) / np.maximum(x, 1e-300), 1.0) * mua_bl


def layers_cal(nm, fm, eu, fb, sat, kb, ad, vd=0.0):
    """Calibration family: dermal bloodless absorption scaled by kb, dermal mu_s' amplitude ad at 500 nm,
    blood packaged in vessels of diameter vd [cm] (0 = homogeneous)."""
    mua_e = fm * melanin_mua(nm, eu) + (1.0 - fm) * base_mua(nm)
    mua_d = fb * packaging(blood_mua(nm, sat), vd) + (1.0 - fb) * kb * base_mua(nm)
    return mua_e, epi_musp(nm) + 0 * nm, mua_d, ad * np.power(nm / 500.0, -DER_B)


def _load_pcad(name):
    a = np.loadtxt(HERE / "data" / name, comments="#")
    return a[:, 0], a[:, 1]


_BIL = _load_pcad("photochemcad_119-abs.txt")   # bilirubin in chloroform, molar extinction cm^-1/M
_BC = _load_pcad("photochemcad_041-abs.txt")    # beta-carotene in hexane


def paper_chrom(nm, p, w, tab):
    """Eq. 1 of arXiv:2201.10695 for one chromophore at V = 1: p eps / w (no 2.303, as printed)."""
    eps = np.maximum(np.interp(nm, tab[0], tab[1], left=0.0, right=0.0), 0.0)   # tables carry small negative noise
    return p * eps / w


def layers_paper2(nm, fm, eu, fb, sat, *, legacy=False):
    """arXiv:2201.10695 Sec. 3.1.2, with phi_m = eu (eumelanin share) and phi_h = 1 - sat (deoxy share):
    mu_ae = Vm (phi_m mu_eu + (1-phi_m) mu_ph) + (1-Vm)(mu_bc,e + mu_base)
    mu_ad = Vb (phi_h mu_hb + (1-phi_h) mu_hbo2 + mu_bil + mu_bc,d) + (1-Vb) mu_base
    Haemoglobin with the 2.303 of Table 2; bilirubin and beta-carotene with ln(10) for decadic extinction (legacy=True reproduces Eq. 1 as printed)."""
    bc_e = paper_chrom(nm, 2.1e-4, 536.8726, _BC); bc_d = paper_chrom(nm, 7e-5, 536.8726, _BC)
    bil = paper_chrom(nm, 0.05, 584.66, _BIL)
    if not legacy:
        bc_e, bc_d, bil = (v * np.log(10.0) for v in (bc_e, bc_d, bil))
    mel = eu * eumel_mua(nm) + (1.0 - eu) * paper_pheo_mua(nm)
    mua_e = fm * mel + (1.0 - fm) * (bc_e + base_mua(nm))
    mua_d = fb * (blood_mua(nm, sat) + bil + bc_d) + (1.0 - fb) * base_mua(nm)
    s = paper_musp(nm)
    return mua_e, s, mua_d, s
