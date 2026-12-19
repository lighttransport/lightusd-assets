"""Fit the angular and radius response on train.npz only.

The angular coefficients are initialized from the unanchored normal-relative
regression, then refined against the normal-anchored model shape with the
profile clip, caps and exit quadrature in the loop. The NIST normal gain is
computed from the calibration C, not fitted to this MC, and the radius is
refitted from normal-incidence radii. Validate separately with
validate_response.py. usage: python -I scripts/fit_response.py <work>
"""
import json
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(Path(__file__).resolve().parent))
import skin_response as skin

work = Path(sys.argv[1])
data = np.load(work/'train.npz')
_, nm, fm, eu, de, fb, sat, r, angle = data['x'].T
tau, v, ell, D, rho = skin.inputs(nm, fm, eu, de, fb, sat)
ret = data['y'][:,0]
count = len(np.unique(angle))
normal = ret.reshape(-1,count)[:,0].repeat(count)
assert np.all(angle.reshape(-1,count)[:,0] == 0)
coeff = []
for knot in skin.KNOTS:
    sel = r == knot
    x = 1 - np.cos(np.deg2rad(angle[sel]))
    ref = ret[sel]
    z = np.column_stack([np.ones_like(x), D[sel], v[sel], tau[sel]/(1+tau[sel])])
    H = np.column_stack([b[:,None]*z for b in (x*x-x**4,x**4-x**10,x**10)])
    # Initial linear fit, weighted with the variance floor used throughout.
    w = 1/np.sqrt(.015+normal[sel])
    c = np.linalg.lstsq(H*(normal[sel]*w)[:,None],
                        (ref-normal[sel]*(1-x*x))*w, rcond=None)[0]
    coeff.append(c.reshape(3,4))

# Refit the angular coefficients with the shipped normal anchoring in the loop.
# The normal return is fixed by the NIST calibration, so the fit compares the
# normal-matched model shape with the MC and includes the profile clip and caps.
cal = json.loads((skin.MODEL/'skin_calibration.json').read_text())
gain = round(float(cal['C']/skin.through(1., 0.)), 6)
incoming = (np.arange(256)+.5)/256
quad = 2*incoming/256
dcoef = np.array([1/10,17/330,1/66])
xin = 1-incoming
fi = np.column_stack([xin**2-xin**4, xin**4-xin**10, xin**10])
bi = 1-xin**2
angular = []
for j, knot in enumerate(skin.KNOTS):
    sel = r == knot
    z = np.column_stack([np.ones(sel.sum()), D[sel], v[sel], tau[sel]/(1+tau[sel])])
    muv = np.cos(np.deg2rad(angle[sel]))
    xv = 1-muv
    fv = np.column_stack([xv**2-xv**4, xv**4-xv**10, xv**10])
    bv = 1-xv**2
    Tv = skin.through(muv, np.full(sel.sum(), knot))
    Tin = skin.through(incoming, np.full(len(incoming), knot))
    cap = np.minimum(Tv[:,None], Tin[None,:])
    capN = np.minimum(skin.through(1., knot), Tin)
    pref = skin.through(1., knot) * gain * rho[sel]
    truth = ret[sel]
    target = normal[sel]
    wt = 1/np.sqrt(.015+target)
    def pred(c):
        W = np.clip(z @ np.asarray(c).reshape(3,4).T, .01, 3.5)
        den = 5/6 + W @ dcoef
        num_v = bv + np.einsum('nk,nk->n', W, fv)
        num_i = bi[None,:] + W @ fi.T
        incident = num_i/den[:,None]
        p = np.minimum(cap, (pref*num_v)[:,None]*incident) @ quad
        pn = np.minimum(capN, pref[:,None]*incident) @ quad
        return p, pn
    def residual(c):
        p, pn = pred(c)
        return (p/pn*target - truth)*wt
    fit = least_squares(residual, coeff[j].ravel(), method='lm',
                        xtol=1e-10, ftol=1e-10, max_nfev=100)
    assert fit.success
    angular.append(fit.x.reshape(3,4))

ok = (angle==0) & (ret>.004)
target = data['y'][ok,2]
def residual(c):
    pred = skin.radius(c, tau[ok], v[ok], ell[ok], de[ok], r[ok])
    return np.log(pred/target)*np.sqrt(ret[ok])

fit = least_squares(residual, [.2,1.6,.4,.2,.6,.01,0], bounds=([0]*6+[-.5],[10]*7),
                    loss='soft_l1', f_scale=.03)
assert fit.success
model = dict(roughness=skin.KNOTS.tolist(), angular=np.round(angular,6).tolist(),
             radius=fit.x.round(6).tolist(), normal_gain=gain)
(skin.MODEL/'skin_response.json').write_text(json.dumps(model,indent=2)+'\n')
