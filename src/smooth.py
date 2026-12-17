"""Soft-min ascent for certificates: maximize softmin_beta(q - R(u)^T y over all columns and u in {0,1}) with L-BFGS,
sharpening beta in stages. Every iterate is a candidate. The true minimum slack is reported and the best y is kept.
usage: smooth.py SET lower|upper p [seconds] [y0.npy]"""
import os,sys,time
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,lp,sets
from scipy.sparse import vstack
from scipy.optimize import minimize

def run(B,p,s,b,seconds=1800,y0=None,betas=(3e3,1e4,3e4,1e5,3e5,1e6,3e6),log=print):
    q,D=lp.qvec(B,p,s,b);A=vstack([lp.R(B,p,s,u).T for u in (0.,1.)]).tocsr();At=A.T.tocsr();qq=np.concatenate([q,q])
    nr=A.shape[1];y=np.zeros(nr) if y0 is None else y0.copy()
    best=[-np.inf,y.copy()];t0=time.time()
    for beta in betas:
        def f(y):
            S=qq-A@y;m=S.min();e=np.exp(-beta*(S-m));Z=e.sum()
            if m>best[0]: best[0]=m;best[1]=y.copy()
            val=m-np.log(Z)/beta;w=e/Z
            return -val, At@w      # minimize -softmin; d(-softmin)/dy = +A^T w
        left=seconds-(time.time()-t0)
        if left<=0: break
        t1=time.time();budget=left/(len(betas)-betas.index(beta))
        def stop(xk):
            if time.time()-t1>budget: raise StopIteration
        r=minimize(f,y,jac=True,method='L-BFGS-B',options=dict(maxiter=100000,maxcor=30,ftol=0,gtol=0,maxfun=100000),
                   callback=stop)
        y=r.x
        log(f'beta={beta:.0e} iters={r.nit} true_min_slack={(qq-A@y).min():.4e} best={best[0]:.4e} {time.time()-t0:.0f}s')
    return best[1],best[0]

if __name__=='__main__':
    name,lab,p=sys.argv[1],sys.argv[2],float(sys.argv[3]);b=1 if lab=='lower' else -1
    sec=float(sys.argv[4]) if len(sys.argv)>4 else 1800
    s=lp.scrit(p);s=np.floor(s*1e6)/1e6 if b==1 else np.ceil(s*1e6)/1e6
    B=lp.build(sets.get(name),False,4)
    y0=None
    if len(sys.argv)>5:
        src=sys.argv[5]
        if src.endswith('.json'):     # warm start from a certificate: rows matched by (parent, child, state)
            import json
            c=json.load(open(src));val={(tuple(map(tuple,a)),tuple(map(tuple,b_)),tuple(z)):Y/c['UNIT'] for a,b_,z,Y in c['rows']}
            y0=np.array([val.get(k,0.0) for k in B['rows']]);print('warm start: matched',sum(k in val for k in B['rows']),'of',len(val),'rows',flush=True)
        else: y0=np.load(src)
    betas=tuple(float(x) for x in os.environ.get('BETAS','3e3,1e4,3e4,1e5,3e5,1e6,3e6').split(','))
    y,m=run(B,p,s,b,sec,y0,betas=betas,log=lambda x:print(name,lab,p,x,flush=True))
    print('RESULT',name,lab,f'p={p:.6f}',f's={s:.6f}','true_min_slack',m,flush=True)
    if m>0: os.makedirs('results/smooth',exist_ok=True);np.save(f'results/smooth/{name}_{lab}_{p:.6f}.npy',y)
