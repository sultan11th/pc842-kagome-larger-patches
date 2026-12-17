"""Primal-dual interior-point method (Mehrotra predictor-corrector) for the certificate LP, with PARDISO.
LP: minimize -tau over x = (y, tau) subject to G x <= h, where G = [R(0)^T 1; R(1)^T 1; 0 1] and h = [q; q; 1].
Normal equations (G^T W G + delta I) dx = r with W = z/s, factorized by PARDISO (ordering once, numeric each step).
The final y is judged only by its true minimum slack min(q - R(u)^T y), computed from the matrix.
usage: ipm.py SET lower|upper p [threads] [warm.json]"""
import os,sys,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,scipy.sparse as sp,lp,sets
DELTA=float(os.environ.get('IPM_DELTA','1e-9'));SAVE=None   # fixed absolute regularization of the normal matrix

def ipm(B,p,s,b,y0=None,maxit=int(os.environ.get("MAXIT","70")),threads=16,log=print,tol=1e-10):
    import pypardiso
    q,D=lp.qvec(B,p,s,b);A=sp.vstack([lp.R(B,p,s,u).T for u in (0.,1.)]).tocsr();nc2,nr=A.shape
    G=sp.vstack([sp.hstack([A,sp.csr_matrix(np.ones((nc2,1)))]),sp.csr_matrix(([1.0],([0],[nr])),shape=(1,nr+1))]).tocsr()
    Gt=G.T.tocsr();h=np.concatenate([q,q,[1.0]]);m,n=G.shape;f=np.zeros(n);f[-1]=-1.0
    y=np.zeros(nr) if y0 is None else y0.copy();sl=np.concatenate([q,q])-A@y;tau=min(sl.min()-1.0,0.0)
    x=np.concatenate([y,[tau]]);s=h-G@x;z=np.ones(m)
    ps=pypardiso.PyPardisoSolver(mtype=2);ps.set_iparm(1,1);ps.set_iparm(2,3);ps.set_iparm(8,10);ps.set_iparm(10,13)
    os.environ['MKL_NUM_THREADS']=str(threads)
    def normal(w):
        N=(Gt@sp.diags(w)@G).tocsr();N=N+sp.diags(DELTA*np.ones(n))
        return sp.triu(N).tocsr()
    t0=time.time();N=normal(z/s);ps.set_phase(11);ps._call_pardiso(N,np.ones(n));log(f'analysis {time.time()-t0:.1f}s m={m} n={n}')
    best=(-np.inf,y.copy())
    for it in range(maxit):
        rx=Gt@z+f;rs=G@x+s-h;mu=s@z/m
        yt=x[:-1];true=(np.concatenate([q,q])-A@yt).min()
        if true>best[0]:
            best=(true,yt.copy())
            if SAVE and true>0: np.save(SAVE,best[1])          # keep the best positive iterate in case the run is stopped
        gap=abs(f@x+h@z)/(1+abs(f@x))
        log(f'it {it:3d} tau {x[-1]: .6e} true_min_slack {true: .6e} mu {mu:.2e} gap {gap:.2e} |rx| {np.abs(rx).max():.1e} |rs| {np.abs(rs).max():.1e} {time.time()-t0:.0f}s')
        if gap<tol and np.abs(rx).max()<1e-9 and np.abs(rs).max()<1e-9: break
        w=z/s;N=normal(w);ps.set_phase(22);ps._call_pardiso(N,np.ones(n));ps.set_phase(33)
        def solve(rc):
            rhs=-rx-Gt@(rc/s+w*rs);dx=ps._call_pardiso(N,rhs)
            ds=-rs-G@dx;dz=rc/s+w*rs+w*(G@dx)
            return dx,ds,dz
        def maxstep(v,dv):
            neg=dv<0;return min(1.0,float((-v[neg]/dv[neg]).min())) if neg.any() else 1.0
        dx,ds,dz=solve(-s*z)                                    # affine (predictor)
        ap,ad=maxstep(s,ds),maxstep(z,dz)
        mu_aff=(s+ap*ds)@(z+ad*dz)/m;sigma=(mu_aff/mu)**3
        dx,ds,dz=solve(-s*z+sigma*mu-ds*dz)                     # corrector
        ap,ad=0.99*maxstep(s,ds),0.99*maxstep(z,dz)
        x=x+ap*dx;s=s+ap*ds;z=z+ad*dz
    yt=x[:-1];true=(np.concatenate([q,q])-A@yt).min()
    if true>best[0]: best=(true,yt.copy())
    return best[1],best[0]

if __name__=='__main__':
    name,lab,p=sys.argv[1],sys.argv[2],float(sys.argv[3]);b=1 if lab=='lower' else -1
    th=int(sys.argv[4]) if len(sys.argv)>4 else 16
    s=lp.scrit(p);s=np.floor(s*1e6)/1e6 if b==1 else np.ceil(s*1e6)/1e6
    B=lp.build(sets.get(name),False,4);y0=None
    if len(sys.argv)>5:
        import json;c=json.load(open(sys.argv[5]))
        val={(tuple(map(tuple,a)),tuple(map(tuple,b_)),tuple(z)):Y/c['UNIT'] for a,b_,z,Y in c['rows']}
        y0=np.array([val.get(k,0.0) for k in B['rows']])
    os.makedirs('results/ipm',exist_ok=True);SAVE=f'results/ipm/{name}_{lab}_{p:.6f}.npy'
    y,m=ipm(B,p,s,b,y0,threads=th,log=lambda x:print(name,lab,p,x,flush=True))
    print('RESULT',name,lab,f'p={p:.6f}',f's={s:.6f}','true_min_slack',m,flush=True)
    if m>0: os.makedirs('results/ipm',exist_ok=True);np.save(f'results/ipm/{name}_{lab}_{p:.6f}.npy',y)
