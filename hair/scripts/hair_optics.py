"""Hair optics and the LightHairBSDF closed form (lengths in fiber radii, as Chiang's sigma_a).

Pigments: sigma_a(nm) = c_eu E(nm) + c_ph P(nm) + dye(nm), E and P power laws normalised to the per-unit
concentrations of d'Eon et al. 2011 (Chiang et al. 2016) at 550 nm, with exponents that reproduce their red
and blue values: E = 0.697 (nm/550)^-3.33 (the eumelanin exponent of the skin model: 0.40 / 1.36 at 650 /
450 nm against d'Eon's 0.419 / 1.37), P = 0.400 (nm/550)^-4.70 (0.182 / 1.03 against 0.187 / 1.05).

Lobes at fiber offset h (Chiang's attenuations, per h): f = Fresnel(eta, cos theta_o cos gamma_o), every internal
pass has the same chord, of projected length 2 cos gamma_t and distance sin gamma_t from the axis, so its
medulla part is 2 sqrt(m^2 - sin^2 gamma_t) (exact geometry, divided by cos theta_t in 3D).
t0 = pass transmittance with absorption only, t = with the scatterers' extinction too;
A(t) = (f, (1-f)^2 t, (1-f)^2 f t^2, (1-f)^2 f^2 t^3 / (1 - f t)), sum f + (1-f)^2 t / (1 - f t) <= 1;
scattered lobe: the light the scatterers intercept, I = (1 - f) sigma / (1 - f t) (each pass, entered with the
unscattered energy (1 - f) (f t)^k, scatters the fraction sigma of it along its chord: cortex Lc / 2, medulla Lm,
cortex Lc / 2, each segment scattering mus / mu_t (1 - e^(-mu_t len)) of what reaches it), split into medulla
and cortex parts, times fitted escape probabilities in [0, 1]. sigma + t <= 1 per pass gives
sum A(t) + I <= 1, so the model creates no energy."""
import numpy as np

ETA = 1.55
def E(nm): return 0.697 * (np.asarray(nm, float) / 550.0) ** -3.33
def P(nm): return 0.400 * (np.asarray(nm, float) / 550.0) ** -4.70
def sigma_a(nm, c_eu, c_ph, dye=0.0): return c_eu * E(nm) + c_ph * P(nm) + dye

def fresnel(eta, c):
    g2 = eta * eta + c * c - 1.0
    g = np.sqrt(np.maximum(g2, 0.0)); r = (g - c) / (g + c); q = (c * (g + c) - 1.0) / (c * (g - c) + 1.0)
    return np.where(g2 < 0, 1.0, 0.5 * r * r * (1.0 + q * q))

def geometry(h, theta):
    so, co = np.sin(theta), np.cos(theta)
    etap = np.sqrt(ETA * ETA - so * so) / co
    gt = np.arcsin(np.clip(h / etap, -1, 1)); go = np.arcsin(np.clip(h, -1, 1))
    cost = np.sqrt(1 - (so / ETA) ** 2)
    return go, gt, cost, co

def passes(h, theta, sa_c, sa_m, mus_m, m, mus_c):
    """(f, t0, t) at offset h"""
    go, gt, cost, co = geometry(h, theta)
    f = fresnel(ETA, co * np.cos(go))
    L = 2 * np.cos(gt) / cost
    Lm = 2 * np.sqrt(np.maximum(m * m - np.sin(gt) ** 2, 0.0)) / cost
    Lc = L - Lm
    t0 = np.exp(-sa_c * Lc - sa_m * Lm)
    t = np.exp(-(sa_c + mus_c) * Lc - (sa_m + mus_m) * Lm)
    return f, t0, t, Lc, Lm

def lobes(f, t):
    a = (1 - f) ** 2
    d = 1 - f * t
    trrt = np.where(d > 0, a * f * f * t ** 3 / np.where(d > 0, d, 1.0), 0.0)   # f t = 1 only at h = +-1, where 1 - f = 0
    return np.stack([f + 0 * t, a * t, a * f * t * t, trrt])

def h_average(theta, sa_c, sa_m=0.0, mus_m=0.0, m=0.0, mus_c=0.0, n=4001):
    """h-averaged unscattered lobes (R, TT, TRT, TRRT+) and the intercepted energy sum A(t0) - sum A(t)"""
    h = np.linspace(-1, 1, n)
    f, t0, t, Lc, Lm = passes(h, theta, sa_c, sa_m, mus_m, m, mus_c)
    A = lobes(f, t); A0 = lobes(f, t0)
    w = np.full(n, 1.0); w[0] = w[-1] = 0.5; w /= w.sum()
    return (A * w).sum(1), ((A0.sum(0) - A.sum(0)) * w).sum()


def interception(h, theta, sa_c, sa_m, mus_m, m, mus_c):
    """(f, t, Im, Ic): per-h unscattered pass transmittance and the light first scattered in medulla / cortex"""
    f, t0, t, Lc, Lm = passes(h, theta, sa_c, sa_m, mus_m, m, mus_c)
    def seg(mus, mua, L):
        mut = mus + mua
        T = np.exp(-mut * L)
        s = np.where(mut > 0, mus / np.where(mut > 0, mut, 1.0), 0.0) * (1 - T)
        return T, s
    T1, s1 = seg(mus_c, sa_c, Lc / 2); T2, s2 = seg(mus_m, sa_m, Lm); T3, s3 = seg(mus_c, sa_c, Lc / 2)
    sig_c = s1 + T1 * T2 * s3; sig_m = T1 * s2
    d = 1 - f * t
    k = np.where(d > 0, (1 - f) / np.where(d > 0, d, 1.0), 0.0)
    return f, t, k * sig_m, k * sig_c, Lc, Lm
