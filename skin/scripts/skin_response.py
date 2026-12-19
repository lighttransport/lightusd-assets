"""Spectral angular and radial profile of the calibrated two-layer skin model."""
from pathlib import Path
import json
import numpy as np
import skin_optics as o

MODEL = Path(__file__).resolve().parents[1] / "model"
KNOTS = np.array([0., .2, .4, .7])


def inputs(nm, fm, eu, de, fb, sat, *, table=False):
    cal = json.loads((MODEL / 'skin_calibration.json').read_text())
    ae, _, ad, sd = o.layers_cal(nm, fm, eu, fb, sat, cal['kb'], cal['ad'], cal['vd'])
    if table:
        # Match the production 5 nm table for the host precision check only.
        grid = np.arange(380., 781., 5.)
        bl = sat*np.interp(nm, grid, o.blood_mua(grid, 1.)) + (1-sat)*np.interp(nm, grid, o.blood_mua(grid, 0.))
        ad = fb*o.packaging(bl, cal['vd']) + (1-fb)*cal['kb']*o.base_mua(nm)
    P, R0, K1, K2, B = json.loads((MODEL / 'skin_coeffs.json').read_text())['values']
    tau = ae * de * P
    v = np.sqrt(ad / (ad + sd))
    ell = 1 / (ad + sd)
    t2 = (1 + tau + .5*tau*tau + tau**3/6)**-2
    derm = t2 * R0 * (1-v) / (1+K1*v+K2*v*v)
    rho = derm + B*(1-t2)*(1-v)**2
    return tau, v, ell, derm/rho, rho


def radius(c, tau, v, ell, depth, rough):
    h = tau / (1+tau)
    scale = 1 + tau * (c[2]+c[3]*h) * (1+c[4]*v)**2
    return (ell * (c[0]/v + c[1]) / scale + depth*c[5]) * (1+c[6]*rough**2)


def profile(c, tau, v, share, rough):
    z = np.stack([np.ones_like(tau), share, v, tau/(1+tau)], axis=-1)
    j = np.clip(np.searchsorted(KNOTS, rough)-1, 0, 2)
    t = np.clip((rough-KNOTS[j])/(KNOTS[j+1]-KNOTS[j]), 0, 1)[..., None, None]
    coeff = (1-t)*c[j] + t*c[j+1]
    return np.moveaxis(np.clip((coeff*z[..., None, :]).sum(-1), .01, 3.5), -1, 0)


def angular(weights, mu):
    b, c, g = weights
    x = 1-mu
    return ((1-x**2)+b*(x**2-x**4)+c*(x**4-x**10)+g*x**10) / (5/6+b/10+c*17/330+g/66)


def through(mu, rough, spec=1., *, narrow=True, strip=True):
    """LightRT, no coat, IOR 1.4. The same cap applies to both directions."""
    a = np.maximum(1/64, rough**2)
    x = 1-mu
    t = np.maximum(a-.28, 0)
    A = 1-1.13*mu/(mu+.62)*t*t/(t+.075)
    B = .017+.044*x+.122*x*x+1.16*x**5/(1+(.74*a+7.7*a*a)/(mu+.087))
    guard = 9-512*mu if narrow else 2-64*mu
    base = np.maximum(0, 1-np.maximum(guard, B+(A-B)*spec/36))
    if not (strip and narrow):
        return base
    extra = (1-spec/36)*4*a/(1+4*a)
    # alpha < 5/64: max of the narrow guard pass and the certified extension
    # strip on [1/16384, 11/128]. Larger alpha: old strip/taper up to 1/32, then base.
    ext = (a < 5/64) & (mu >= 1/16384) & (mu <= 11/128)
    old = np.where(mu >= 1/16384, np.maximum(base,np.minimum(2-64*mu,extra)),base)
    return np.where(ext, np.maximum(base, extra), old)


def normal_gain():
    return json.loads((MODEL / 'skin_response.json').read_text())['normal_gain']


def integrate(rho, rough, weights, mu, spec=1., count=256, *, narrow=True, strip=True, anchor=False):
    """Directional-hemispherical albedo by cosine-weighted midpoint quadrature.
    anchor: divide the profile product by its value at normal and apply the normal gain (LightRT)."""
    incoming = (np.arange(count)+.5)/count
    def f(w, m):
        return (1-.97*(1-m)**6)/(1-.97/28) if w is None else angular(w, m)
    scale = through(1., rough, spec)*rho*f(weights, mu)
    if anchor:
        scale = scale*normal_gain()/f(weights, 1.)
    cap = np.minimum(through(mu, rough, spec, narrow=narrow,strip=strip)[..., None], through(incoming, rough[..., None], spec, narrow=narrow,strip=strip))
    incident = f(None if weights is None else weights[..., None], incoming)
    return np.minimum(cap, scale[..., None]*incident) @ (2*incoming/count)
