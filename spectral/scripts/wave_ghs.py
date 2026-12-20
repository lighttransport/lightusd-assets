"""EXT-006 isotropic KC3 reference. Lengths in nm. Requires numpy and scipy."""
from math import pi, exp, expm1, sqrt, cos, radians
from scipy.integrate import quad
from scipy.special import j0, k1
import numpy as np


def continuous(g, radius, cutoff=48):
    """Inverse Hankel transform of the compound Poisson characteristic
    function after subtracting its atom. Radius = Lc |q|.
    """
    def integrand(t):
        phi = min(1., t*k1(t))
        return t*j0(radius*t)*exp(g*(phi-1))*(-expm1(-g*phi))
    value, error = quad(integrand, 0, cutoff, points=[.001,.01,.1,1,5,15],
                        epsabs=1e-12, epsrel=1e-10, limit=4000)
    if error > 1e-9 or value < -1e-10:
        raise ArithmeticError((g, radius, value, error))
    return value/(2*pi)


def profile(h, length, nm, a, b, tangent_sum, f0=.8, budget=(1.,1.)):
    """Return mirror mass, raw SSA, bounded SSA and all-order continuous BRDF."""
    k = 2*pi*h/nm
    scale = length/nm
    r = scale*tangent_sum
    g = (k*(a+b))**2
    def fresnel(mu):
        return f0+(1-f0)*(1-mu)**5
    def mirror(mu, cap):
        return min(cap, fresnel(mu)*exp(-(2*k*mu)**2))
    d = mirror(a,budget[0])
    f = fresnel(.5*sqrt(tangent_sum**2+(a+b)**2))
    p = scale**2/(pi*(1+r*r)**2)
    raw = -expm1(-g)*f
    limited = min(raw,budget[0]-d,budget[1]-mirror(b,budget[1]))
    return d, raw*p, limited*p, f*scale**2*continuous(g,r)


if __name__ == '__main__':
    for r in (0,.25,1,5,20):
        assert abs(continuous(1e-6,r)/1e-6-1/(pi*(1+r*r)**2)) < 1e-6
        for g in (.01,1,100,800):
            assert abs(continuous(g,r)-continuous(g,r,64)) < 1e-10
    print('skin,height,length,nm,angle,delta,raw,limited,ghs')
    for skin, heights in [(False,[27,91,138,280,808]),(True,[5,10,20,40,80,160])]:
        for h in heights:
            for length in (250,1000,10000):
                for nm in range(380,781,10):
                    for angle in (0,45,75,85,89.9):
                        mu = cos(radians(angle))
                        # Isolated interface, unit budget, no substrate.
                        row = profile(h,length,nm,mu,mu,0,.04 if skin else .8)
                        assert np.isfinite(row).all()
                        print(int(skin),h,length,nm,angle,*row,sep=',')
