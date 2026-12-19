"""Independent, disjoint skin cases. Run from skin/ after building WORK/study and passing WORK."""
import sys, subprocess, pathlib, json
import numpy as np
from scipy.stats import qmc
sys.path.insert(0, str(pathlib.Path('scripts').resolve()))
import skin_optics as o
cal = json.loads(pathlib.Path('model/skin_calibration.json').read_text())
work = pathlib.Path(sys.argv[1])
work.mkdir(exist_ok=True)
exe = work / 'study'
def cases(seed, count, angles, roughs):
    for i, row in enumerate(qmc.Sobol(6,seed=seed).random_base2(count)):
        a,b,c,d,e,f=row
        fm,eu,de,fb,sat=.002*200**a,b,(10+140*c)*1e-4,.002*40**d,.5+.5*e
        for nm in [380, 780, 380+400*f, 435+160*f]:
            for rough in roughs:
                for ang in angles:
                    yield i,nm,fm,eu,de,fb,sat,rough,ang
def run(name, rows, n, seed):
    rows=np.array(list(rows))
    lines=[]
    for j,(_,nm,fm,eu,de,fb,sat,r,a) in enumerate(rows):
        coeff=o.layers_cal(nm,fm,eu,fb,sat,cal['kb'],cal['ad'],cal['vd'])
        lines.append(' '.join(map(str,[n,seed+j,r,np.cos(np.deg2rad(a)) if a>=0 else a,de,*coeff])))
    res=subprocess.check_output([exe],input='\n'.join(lines)+'\n',text=True)
    data=np.loadtxt(res.splitlines())
    assert data.shape==(len(rows),26) and np.isfinite(data).all()
    np.savez(work/(name+'.npz'),x=rows,y=data,n=n)
    print(name,len(rows),data[:,3].sum(),flush=True)
if '--strip' in sys.argv[2:]:
    run('strip',cases(8543,3,[89.12,89.3,89.5,89.75,89.9,89.99],
                       [0,.2,.4,.55,.7]),5000,600000)
    sys.exit(0)
if '--fresh' in sys.argv[2:]:
    # Confirmation set for the normal anchoring: new settings, unseen roughnesses and angles.
    run('fresh',cases(4057,4,[0,20,45,60,75,85,88],[.1,.3,.5,.65]),8000,700000)
    sys.exit(0)
if '--grazing' in sys.argv[2:]:
    run('grazing',cases(2831,3,[88.3,88.6,88.9,89,89.04,89.08,89.12],
                         [.2,.4,.55,.7]),5000,500000)
    sys.exit(0)
run('train',cases(173,6,[0,40,60,70,80,85,89],[0,.2,.4,.7]),5000,100000)
run('test',cases(991,5,[0,15,30,50,65,70,75,82,85,87,89],[0,.2,.4,.55,.7]),8000,200000)
run('bins',((0,550,.1,.9,.006,.02,.75,r,-k) for r in [0,.2,.4,.7] for k in range(1,9)),150000,300000)
run('dark',((i,450,.27,.9,.009,.02,.75,0,a) for i in range(4) for a in [0,70,85]),500000,400000)
