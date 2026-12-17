"""First-order (PDLP) search for certificates. A run returns multipliers y and their true minimum slack, computed
from the full constraint matrix (not the solver's report). Positive true slack means a certificate candidate, which
src/certify.py then rounds and checks exactly.
usage: pdlp.py SET lower|upper p1,p2,... seconds [tol=1e-9]"""
import os,sys,time,json
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,lp,sets,highspy
from scipy.sparse import vstack,hstack

def system(B,p,s,b):
    q,D=lp.qvec(B,p,s,b);nc=len(q)
    A=vstack([hstack([lp.R(B,p,s,u).T,np.ones((nc,1))]) for u in (0.,1.)]).tocsc()
    return A,np.concatenate([q,q])

def solve(B,p,s,b,seconds,tol=1e-9,ybox=1e4,y0=None):
    A,rhs=system(B,p,s,b);nr=A.shape[1]-1
    h=highspy.Highs();h.setOptionValue('output_flag',False);h.setOptionValue('solver','pdlp')
    h.setOptionValue('time_limit',float(seconds));h.setOptionValue('pdlp_optimality_tolerance',tol)
    L=highspy.HighsLp();L.num_col_=nr+1;L.num_row_=A.shape[0];c=np.zeros(nr+1);c[-1]=-1;L.col_cost_=c
    lb=np.full(nr+1,-ybox);lb[-1]=-1;ub=np.full(nr+1,ybox);ub[-1]=1;L.col_lower_=lb;L.col_upper_=ub
    L.row_lower_=np.full(A.shape[0],-highspy.kHighsInf);L.row_upper_=rhs
    L.a_matrix_.format_=highspy.MatrixFormat.kColwise;L.a_matrix_.start_=A.indptr;L.a_matrix_.index_=A.indices;L.a_matrix_.value_=A.data
    h.passModel(L);h.run()
    y=np.array(h.getSolution().col_value)[:-1]
    sl=rhs-A[:,:-1]@y
    return y,float(sl.min()),h.modelStatusToString(h.getModelStatus())

_B=None
def _job(a):
    p,b,sec,tol=a;s=lp.scrit(p);s=np.floor(s*1e6)/1e6 if b==1 else np.ceil(s*1e6)/1e6
    t=time.time();y,m,st=solve(_B,p,s,b,sec,tol)
    return p,s,m,st,time.time()-t,y

if __name__=='__main__':
    import multiprocessing as mp
    name,lab=sys.argv[1],sys.argv[2];b=1 if lab=='lower' else -1
    ps=[float(x) for x in sys.argv[3].split(',')];sec=float(sys.argv[4]);tol=float(sys.argv[5]) if len(sys.argv)>5 else 1e-9
    _B=lp.build(sets.get(name),False,16)
    os.makedirs('results/pdlp',exist_ok=True)
    with mp.get_context('fork').Pool(len(ps)) as P:
        for p,s,m,st,dt,y in P.imap_unordered(_job,[(p,b,sec,tol) for p in ps]):
            print(name,lab,f'p={p:.6f} s={s:.6f} true_min_slack={m:.3e} status={st} {dt:.0f}s',flush=True)
            if m>0: np.save(f'results/pdlp/{name}_{lab}_{p:.6f}.npy',y)
