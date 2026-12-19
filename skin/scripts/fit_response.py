"""Fit only on train.npz. Validate separately with validate_response.py."""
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
coeff = []
for knot in skin.KNOTS:
    sel = r == knot
    x = 1 - np.cos(np.deg2rad(angle[sel]))
    ref = ret[sel]
    count = len(np.unique(angle[sel]))
    assert np.all(angle[sel].reshape(-1,count)[:,0] == 0)
    normal = ref[::count].repeat(count)
    z = np.column_stack([np.ones_like(x), D[sel], v[sel], tau[sel]/(1+tau[sel])])
    H = np.column_stack([b[:,None]*z for b in (x*x-x**4,x**4-x**10,x**10)])
    # Fit absolute returns with a variance floor rather than dividing by dim noisy signals.
    w = 1/np.sqrt(.015+normal)
    c = np.linalg.lstsq(H*(normal*w)[:,None], (ref-normal*(1-x*x))*w, rcond=None)[0]
    coeff.append(c.reshape(3,4))

ok = (angle==0) & (ret>.004)
target = data['y'][ok,2]
def residual(c):
    pred = skin.radius(c, tau[ok], v[ok], ell[ok], de[ok], r[ok])
    return np.log(pred/target)*np.sqrt(ret[ok])

fit = least_squares(residual, [.2,1.6,.4,.2,.6,.01,0], bounds=([0]*6+[-.5],[10]*7),
                    loss='soft_l1', f_scale=.03)
assert fit.success
model = dict(roughness=skin.KNOTS.tolist(), angular=np.round(coeff,6).tolist(), radius=fit.x.round(6).tolist())
(skin.MODEL/'skin_response.json').write_text(json.dumps(model,indent=2)+'\n')
