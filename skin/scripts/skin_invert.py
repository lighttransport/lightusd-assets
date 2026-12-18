"""RGB -> biophysical skin parameters -> spectrum, by inverting the closed-form skin model (version 2).

The forward model maps q = (melanin, epidermis um, blood, oxygenation) to a reflectance spectrum on 380-780 nm
(5 nm), then to RGB through spectral sensitivities S (81 x 3) under an illuminant E, white-balanced so a perfect
white reflector gives (1, 1, 1). Three RGB values do not determine four parameters, so the inversion minimises
    sum_c ((RGB_c(q) - rgb_c) / sigma)^2 + sum_k ((z_k - mu_k) / s_k)^2
over z = logit of q within its range, with a Gaussian prior (mu, s) fitted to measured skin (fit_priors.py).
Levenberg-Marquardt, vectorised over pixels, numerical Jacobian.
Like the paper (arXiv:2201.10695), the input is a diffuse albedo; the eumelanin share is fixed."""
import json, pathlib
import numpy as np
import skin_model as m, skin_optics as o

NM = np.arange(380.0, 781.0, 5.0)
LO = np.array([0.002, 10.0, 0.002, 0.5]); HI = np.array([0.40, 150.0, 0.08, 1.0])
HERE = o.HERE

def z_to_q(z): return LO + (HI - LO) / (1 + np.exp(-z))
def q_to_z(q):
    t = np.clip((q - LO) / (HI - LO), 1e-6, 1 - 1e-6); return np.log(t / (1 - t))

class Skin:
    def __init__(self, F0=0.0, C=1.0):
        self.x = np.array(json.loads((HERE / "model" / "skin_coeffs.json").read_text())["values"])
        self.cal = json.loads((HERE / "model" / "skin_calibration.json").read_text())
        self.F0, self.C = F0, C   # measurement = F0 + C rho (NIST 8/h: F0 0.0278, C 1.035); albedo: 0, 1
    def spectrum(self, q):
        q = np.atleast_2d(q); c = self.cal
        r = m.rho(self.x, NM[None, :], q[:, :1], c["eumelanin_share"], q[:, 1:2] * 1e-4, q[:, 2:3], q[:, 3:4], c["kb"], c["ad"], c.get("vd", 0.0))
        return self.F0 + self.C * r

class Camera:
    """RGB = (S^T (E refl)) / (S^T E): white-balanced camera or observer response."""
    def __init__(self, sens, illum):
        self.W = sens * illum[:, None]; self.W = self.W / self.W.sum(0, keepdims=True)
    def rgb(self, spec): return spec @ self.W

def srgb_observer(cmf):
    """Linear Rec.709 primaries as sensitivities: x_bar, y_bar, z_bar times the XYZ -> sRGB matrix."""
    M = np.array([[3.2404542, -1.5371385, -0.4985314], [-0.9692660, 1.8760108, 0.0415560], [0.0556434, -0.2040259, 1.0572252]])
    return cmf @ M.T

class Inverter:
    def __init__(self, skin, cam, prior, sigma=0.004):
        self.skin, self.cam, self.sigma = skin, cam, sigma
        self.mu, self.s = np.array(prior["mu"]), np.array(prior["s"])
    def resid(self, z, rgb):
        return np.concatenate([(self.cam.rgb(self.skin.spectrum(z_to_q(z))) - rgb) / self.sigma, (z - self.mu) / self.s], axis=1)
    def solve(self, rgb, iters=60):
        rgb = np.atleast_2d(rgb); n = len(rgb)
        z = np.tile(self.mu, (n, 1)); lam = np.full(n, 1e-2)
        r = self.resid(z, rgb); cost = (r ** 2).sum(1)
        for _ in range(iters):
            J = np.empty((n, r.shape[1], 4)); h = 1e-4
            for k in range(4):
                dz = np.zeros(4); dz[k] = h; J[:, :, k] = (self.resid(z + dz, rgb) - r) / h
            A = np.einsum("nik,nil->nkl", J, J); g = np.einsum("nik,ni->nk", J, r)
            A = A + lam[:, None, None] * np.eye(4) * (1 + np.einsum("nkk->nk", A)[:, :, None])
            step = np.linalg.solve(A, -g[:, :, None])[:, :, 0]
            zn = z + step; rn = self.resid(zn, rgb); cn = (rn ** 2).sum(1)
            ok = cn < cost
            z[ok], r[ok], cost[ok] = zn[ok], rn[ok], cn[ok]
            lam = np.where(ok, lam * 0.3, lam * 10.0)
        q = z_to_q(z)
        return q, self.skin.spectrum(q), np.sqrt(((self.cam.rgb(self.skin.spectrum(q)) - rgb) ** 2).mean(1))

def load_prior(): return json.loads((HERE / "model" / "skin_prior.json").read_text())


def smooth_correction(W, n=8):
    """81 x 3 matrix K: for an RGB residual r, delta = r @ K.T is the smoothest spectrum (cosine series of n terms,
    least sum k^2 c_k^2, with a small weight on k = 0) whose response W^T delta is exactly r."""
    B = np.cos(np.arange(n)[:, None] * np.pi * (NM[None, :] - 380) / 400)     # n x 81
    Dinv = 1.0 / np.maximum(np.arange(n) ** 2, 0.05)
    A = B @ W                                                                     # n x 3
    C = (Dinv[:, None] * A) @ np.linalg.inv(A.T @ (Dinv[:, None] * A))           # n x 3
    return (C.T @ B).T                                                            # 81 x 3


def invert_exact(inv, rgb, iters=60):
    """Inversion, then the smoothest correction of the RGB residual in the input's own space: the returned
    spectrum reproduces rgb exactly and keeps the skin model's shape. Returns q, spectrum, corrected spectrum."""
    q, spec, _ = inv.solve(rgb, iters)
    K = smooth_correction(inv.cam.W)
    return q, spec, spec + (np.atleast_2d(rgb) - inv.cam.rgb(spec)) @ K.T
