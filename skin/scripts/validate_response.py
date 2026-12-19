"""Holdout validation. usage: python -I scripts/validate_response.py <sweep directory>"""
from pathlib import Path
import json
import sys
import subprocess
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import skin_response as s

work = Path(sys.argv[1])
model = json.loads((s.MODEL/'skin_response.json').read_text())
train, test, bins, dark = [np.load(work/(tag+'.npz')) for tag in ('train','test','bins','dark')]
assert not set(train['x'][:,2]).intersection(test['x'][:,2])
assert all(np.all(z['y'][:,3]==0) for z in [train,test,bins,dark]), "truncated Smith walks"
_, nm, fm, eu, de, fb, sat, rough, angle = test['x'].T
y = test['y']
tau,v,ell,D,rho = s.inputs(nm,fm,eu,de,fb,sat)
w = s.profile(np.array(model['angular']),tau,v,D,rough)
mu = np.cos(np.deg2rad(angle))
pred = s.integrate(rho,rough,w,mu)
old = s.integrate(rho,rough,None,mu,narrow=False)
narrow = s.integrate(rho,rough,w,mu,strip=False)
wide = s.integrate(rho,rough,w,mu,narrow=False)
anchored = s.integrate(rho,rough,w,mu,anchor=True)
normal = angle == 0
def at_zero(a):
    return np.repeat(a[normal],len(np.unique(angle)))
def rms(x):
    return np.sqrt(np.mean(x*x))
def stats(mask):
    out = []
    for p in (old,wide,narrow,pred,anchored):
        shape = p/at_zero(p)*at_zero(y[:,0])
        out.append(f"{rms(p[mask]-y[mask,0]):.5f} / {rms(shape[mask]-y[mask,0]):.5f}")
    return " | ".join(out)
lines = ["# Independent spectral response check", "",
    "Train on 64 Sobol skin settings (seed 173). Test on 32 disjoint settings (seed 991),",
    "four wavelengths per setting including 380 and 780 nm, 11 incident angles from 0 to 89°,",
    "five roughnesses including the unseen 0.55. 7,040 held-out cases, 8,000 photons each.",
    "The 3D HG volume walk uses v3 packaging. Rough air boundaries use the LightRT Smith GGX",
    "walk with Fresnel refraction in both directions. Zero denotes a smooth Fresnel reference.",
    "No Smith walk exhausted its bounce budget. This reference shares the boundary sampler",
    "with LightRT, and uses a separate volume estimator from the closed form.", "",
    "Fixed and Optical use the original guard. Narrow uses the optical profile with the guard fading from 8/512 to 9/512. Strip adds the certified grazing pass, including the smooth-coat extension above 1/32 (α < 5/64, μ ≤ 11/128).",
    "Anchored (shipped) divides the profile by its value at normal and applies the NIST normal gain",
    f"{s.normal_gain():.6f} (calibration C over the IOR 1.4 normal pass): no constant is fitted to this MC.",
    "The angular coefficients were refit on the training archive with this anchoring, profile clip and caps in the loop.",
    "Each cell is RMS absolute reflectance error / RMS after matching each normal return to MC to isolate angular shape.",
    "The kernel is integrated over exits including both caps (256 cosine midpoint samples),",
    "IOR 1.4, specular weight one, no coat. Surface reflection excluded on both sides.",
    "MC sampling noise is present in both errors.", "",
    "| Cases | Fixed | Optical | Narrow | Strip | Anchored |","|---|---|---|---|---|---|",f"| All | {stats(angle>=0)} |"]
for r in np.unique(rough):
    lines.append(f"| Roughness {r:g} | {stats(rough==r)} |")
for a in np.unique(angle):
    lines.append(f"| {a:g}° | {stats(angle==a)} |")

# Bin-averaged BRDF reciprocity: mass in an exit bin divided by its projected area.
lines += ["","## Bidirectional bins","",
    "Preset III, 550 nm. Draw incidence cosine-weighted within each of eight equal cosine bins,",
    "150,000 photons per bin. Divide exit weight by bin projected solid angle to recover",
    "the azimuth-averaged BRDF. Report RMS asymmetry relative to RMS magnitude.",
    "The model uses 32 midpoint samples on each axis within each bin.","",
    "| Roughness | MC asymmetry | Model asymmetry | BRDF RMS error (sr⁻¹) |","|---|---:|---:|---:|"]
for r in np.unique(bins['x'][:,7]):
    B = bins['y'][bins['x'][:,7]==r,18:] / (np.pi*(2*np.arange(8)+1)/64)
    t,u,_,d,A = s.inputs(np.array([550.]),.1,.9,.006,.02,.75)
    f = s.profile(np.array(model['angular']),t,u,d,r)
    m = (np.arange(256)+.5)/256
    T = s.through(m,r)
    F = s.angular(f,m)
    K = np.minimum(s.through(1.,r)*A*np.outer(F,F),np.minimum.outer(T,T))/np.pi
    q = m.reshape(8,32)
    q = q/q.sum(1)[:,None]
    P = np.einsum("ijkl,ij,kl->ik",K.reshape(8,32,8,32),q,q)
    lines.append(f"| {r:g} | {rms(B-B.T)/rms(B):.4f} | {rms(P-P.T)/rms(P):.2g} | {rms(P-B):.5f} |")

A = dark['y'][:,0].reshape(-1,3)
lines += ["","## Dark blue repeat","",
    "Preset V at 450 nm, smooth boundary. Four seeds with 500,000 packets per direction.",
    f"Normal return {A[:,0].mean():.6f}. Ratios of mean return at 70° and 85° to normal",
    f"are {A[:,1].mean()/A[:,0].mean():.4f} and {A[:,2].mean()/A[:,0].mean():.4f}.",
    "This weak signal has higher relative noise than most wavelengths.", "",
    "## Spatial diffusion", "",
    "Normal incidence, MC return above 0.004. Median and 90th percentile absolute relative",
    "mean-radius error. CDF error is mean absolute error over 14 log-spaced radii from",
    "0.0025 to 20.48 mm. Returned-weight mean weights each case by its MC albedo.", "",
    "| Profile | Median | p90 | CDF error | Returned-weight mean CDF error |",
    "|---|---:|---:|---:|---:|"]
mask = normal & (y[:,0]>.004)
rad = s.radius(model['radius'],tau,v,ell,de,rough)
orig = D*ell*(.241871/v+1.43322)+(1-D)*.372709*de
for title,R,gamma in [('Previous',orig,True),('Radius only',rad,True),('Radius and exponential distance',rad,False)]:
    err = abs(R[mask]/y[mask,2]-1)
    h = np.ldexp(.00025,np.arange(14))[None,:]/R[mask,None]
    cdf = 1-(1+2*h)*np.exp(-2*h) if gamma else 1-np.exp(-h)
    diff = np.mean(abs(cdf-y[mask,4:18]),axis=1)
    lines.append(f"| {title} | {np.median(err):.4f} | {np.percentile(err,90):.4f} | {diff.mean():.4f} | {np.average(diff,weights=y[mask,0]):.4f} |")
lines.append(f"\n{mask.sum()} spatial cases above threshold out of {normal.sum()} normal cases.")
# Compare with compiled LightRT, independently of the Python implementation.
payload = ''.join(' '.join(map(str,row[1:]))+'\n' for row in test['x'])
raw = subprocess.check_output([work/'response_dump'], input=payload,text=True)
host = np.loadtxt(raw.splitlines())
assert host.shape == (len(pred),3)
raw_r = np.max(abs(host[:,2]/(10*rad)-1))
raw_a = np.max(abs(host[:,0]-anchored))
tt, vv, ll, dd, rr = s.inputs(nm,fm,eu,de,fb,sat,table=True)
table_pred = s.integrate(rr,rough,s.profile(np.array(model['angular']),tt,vv,dd,rough),mu,anchor=True)
table_rad = s.radius(model['radius'],tt,vv,ll,de,rough)
dr = np.max(abs(host[:,2]/(10*table_rad)-1))
da = np.max(abs(host[:,0]-table_pred))
ds = np.max(abs(host[:,0]-host[:,1]))
print("kernel differences",da,ds,dr)
if not (da<1e-5 and ds<1e-5 and dr<1e-5):
    raise ValueError("compiled kernel differs from reference")
lines.extend(["", "## Kernel validation", "",
    f"Across all {len(pred)} cases, using the production 5 nm Hb grid, the host integral differs from Python by at most {da:.3g}.",
    f"Reversing both directions changes the integral by at most {ds:.3g}.",
    f"Maximum relative radius difference {dr:.3g}.",
    f"Against the native Hb grid the corresponding maxima are {raw_a:.5f} and {raw_r:.5f}.",
    f"Compiled reflectance RMS against MC is {rms(host[:,0]-y[:,0]):.5f}."])

# Incident cosines below the certified strip floor 1/16384. The pass is zero there;
# measure how much reflectance a hypothetical continuation of the strip would add.
ep = 1/16384
gx, gw = np.polynomial.legendre.leggauss(16)
mi = (gx + 1)/2 * ep
wm = gw/2 * ep
a = np.maximum(1/64, rough**2)
extra = (1 - 1/36) * 4*a/(1 + 4*a)
def angular_w(m, ww):
    x = 1 - m
    b, c, g = ww
    return ((1 - x*x) + b*(x*x - x**4) + c*(x**4 - x**10) + g*x**10) / (5/6 + b/10 + c*17/330 + g/66)
f1 = angular_w(np.ones_like(tau), w)
fv = angular_w(mu, w)
fi = angular_w(mi[None, :], w[:, :, None])
Tv = s.through(mu, rough)
T1 = s.through(1., rough)
scale = T1*rho*fv*s.normal_gain()/f1
cap = np.minimum(Tv, extra)
missing = (np.minimum(cap[:, None], scale[:, None]*fi) * (2*mi[None, :]) * wm[None, :]).sum(axis=1)
rel_missing = missing/anchored
lines += ["", "## Below the certified grazing floor", "",
    f"The strip certificates stop at cosine 1/16384 (a band 0.0035 degrees from the horizon).",
    f"The skin pass is zero inside it, so the layer budget stays valid without a further certificate.",
    f"The cosine-weighted hemisphere fraction of the band is (1/16384)^2 = {ep*ep:.3g}.",
    f"Hypothetically continuing the strip pass below the floor changes the anchored directional",
    f"reflectance on these {len(pred)} cases by at most {missing.max():.3g} absolute (median {np.median(missing):.3g};",
    f"maximum relative {rel_missing.max():.3g}), below the held-out anchored MC RMS {rms(anchored-y[:,0]):.5f} by seven orders of magnitude.",
    "The view cosine is clamped at 1e-4 and the incident cosine is not; the resulting elastic swap gap",
    "is confined to this band and has the same negligible integrated effect."]
# Normal anchoring, confirmed on a sweep generated after the choice (measure_response.py --fresh):
# new settings, roughness 0.1/0.3/0.5/0.65 and angles not in the train or test sweeps.
if (work/'fresh.npz').exists():
    fr = np.load(work/'fresh.npz')
    _, nm, fm, eu, de, fb, sat, rough, angle = fr['x'].T
    assert not set(np.r_[train['x'][:,2],test['x'][:,2]]).intersection(fm)
    assert np.all(fr['y'][:,3] == 0)
    truth = fr['y'][:,0]; mu = np.cos(np.deg2rad(angle))
    tau,v,_,D,rho = s.inputs(nm,fm,eu,de,fb,sat)
    w = s.profile(np.array(model['angular']),tau,v,D,rough)
    strip_f, anch_f = s.integrate(rho,rough,w,mu), s.integrate(rho,rough,w,mu,anchor=True)
    fixed_f = s.integrate(rho,rough,None,mu,narrow=False)
    lines += ["", "## Fresh confirmation of the normal anchoring", "",
        f"{len(mu)} cases (seed 4057, 16 settings, four wavelengths, 8,000 photons), generated after the",
        "anchoring was chosen. RMS absolute reflectance error.", "",
        "| Cases | Fixed | Strip | Anchored |", "|---|---:|---:|---:|"]
    for name,idx in ([("All",angle>=0)]+[(f"{a:g}°",angle==a) for a in np.unique(angle)] +
                     [(f"Roughness {r:g}",rough==r) for r in np.unique(rough)]):
        lines.append(f"| {name} | {rms((fixed_f-truth)[idx]):.5f} | {rms((strip_f-truth)[idx]):.5f} | {rms((anch_f-truth)[idx]):.5f} |")
# Separate sweep after choosing the guard on the original comparison.
seen = set(np.r_[train['x'][:,2],test['x'][:,2]])
for tag,seed in [('grazing',2831),('strip',8543)]:
    fresh = np.load(work/(tag+'.npz'))
    _, nm, fm, eu, de, fb, sat, rough, angle = fresh['x'].T
    assert not seen.intersection(fm)
    seen.update(fm)
    assert np.all(fresh['y'][:,3] == 0)
    truth = fresh['y'][:,0]
    mu = np.cos(np.deg2rad(angle))
    def prediction(table=False, **options):
        tau,v,_,D,rho = s.inputs(nm,fm,eu,de,fb,sat,table=table)
        w = s.profile(np.array(model['angular']),tau,v,D,rough)
        return s.integrate(rho,rough,w,mu,**options)
    before, mid, after = prediction(narrow=False), prediction(strip=False), prediction()
    anch = prediction(anchor=True)
    assert np.all(after >= mid-1e-12) and np.all(mid >= before-1e-12)
    assert np.all(mid[mu<=1/64] == 0) and np.all(after > 0)
    payload = ''.join(' '.join(map(str,row[1:]))+chr(10) for row in fresh['x'])
    raw = subprocess.check_output([work/'response_dump'],input=payload,text=True)
    host = np.loadtxt(raw.splitlines())
    err = np.max(abs(host[:,:2]-prediction(table=True,anchor=True)[:,None]))
    assert err < 1e-5, err
    lines += ["", f"## Fresh {tag} sweep", "",
        f"Eight new Sobol settings (seed {seed}), four wavelengths, roughness {np.unique(rough)}.",
        f"{len(mu)} cases at 5,000 photons each. Maximum host discrepancy in either direction {err:.3g}.",
        "Entries are RMS absolute reflectance errors. Only the strip allows skin return below cosine 1/64.",
        "", "| Cases | Original guard | Narrow guard | Strip | Anchored |", "|---|---:|---:|---:|---:|"]
    for name,idx in ([(f"{a:g}°",angle==a) for a in np.unique(angle)] +
                     [(f"Roughness {r:g}",rough==r) for r in np.unique(rough)]):
        lines.append(f"| {name} | {rms((before-truth)[idx]):.5f} | {rms((mid-truth)[idx]):.5f} | {rms((after-truth)[idx]):.5f} | {rms((anch-truth)[idx]):.5f} |")
report = '\n'.join(lines)+'\n'
print(report)
(s.MODEL.parent/'reports/validate_response.md').write_text(report)
