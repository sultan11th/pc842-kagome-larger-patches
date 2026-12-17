"""Exact certificate for one witness. usage: certify.py SET lower|upper p s [out.json]
p and s are decimals with 6 digits (denominator N = 10^6). Solves the LP in floating point, rounds the multipliers to
integers Y (y = Y / UNIT) and checks with exact integers that q - R(u)^T y > 0 on every nonempty column at u = 0 and 1."""
import sys,os,time,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from fractions import Fraction as Fr
import numpy as np,lp,sets
N=10**6;UNIT=10**12
def laws(P,Sn):
    """integer numerators over N^3 of T(p) and S(s), p=P/N, s=Sn/N"""
    q=N-P;t=(q**3,P*q*q,3*P*P*N-2*P**3)
    r=N-Sn;s_=(r**3+3*Sn*r*r,Sn*Sn*r,Sn**3)
    assert t[0]+3*t[1]+t[2]==N**3 and s_[0]+3*s_[1]+s_[2]==N**3
    return t,s_
def exact_check(B,Y,b,P,Sn):
    t,s_=laws(P,Sn)
    Fn=3*Sn**2*(t[1]+t[2])*N-Sn**3*t[2]-N**6   # F * N^6
    d=t[1]+t[2]-s_[1]-s_[2];e=d+t[1]-s_[1];D=d-e  # times N^3
    assert D>0,'D'
    assert (Fn<0 if b==1 else Fn>0),'phase'
    M=B['M'];nc=len(B['cols'])
    Yl=[int(v) for v in Y]
    def mty(A):   # exact A^T Y as python ints
        A=A.tocsc();out=[0]*nc;ind=A.indices;ptr=A.indptr;dat=A.data
        for c in range(nc):
            out[c]=sum(int(dat[k])*Yl[ind[k]] for k in range(ptr[c],ptr[c+1]))
        return out
    V={k:mty(A) for k,A in M.items()}
    mins={}
    for u,la in ((0,s_),(1,t)):
        # slack * D * N^3 * UNIT  = UNIT*(-b*{d,e,0}*N^3... ) careful: q = -b d/D -> q*D*N^3*UNIT/N^3 ...
        # R^T y * N^3 = E^T Y*N^3 - sum_g la[g] A_g^T Y - t[g] B_g^T Y   (all over UNIT)
        worst=None
        for c in range(nc):
            qc=0
            if c==B['free']: qc=-b*d
            elif c==B['wired']: qc=-b*e
            # slack*UNIT*N^3*D = qc*UNIT*N^3 - D*(RtY*N^3)
            rty=V['E'][c]*N**3-sum(la[g]*V[(0,g)][c]+t[g]*V[(1,g)][c] for g in range(3))
            val=qc*UNIT*N**3-D*rty
            if worst is None or val<worst: worst=val
        mins[u]=Fr(worst,UNIT*N**3*D)
    return mins,Fn,D
if __name__=='__main__':
    name,lab,ps,ss=sys.argv[1:5];b=1 if lab=='lower' else -1
    P=int(round(float(ps)*N));Sn=int(round(float(ss)*N));p=P/N;s=Sn/N
    B=lp.build(sets.get(name),False,16)
    if os.environ.get('YFILE'):
        y=np.load(os.environ['YFILE']);print('multipliers from',os.environ['YFILE'],flush=True)
    else:
        form=os.environ.get('FORM','h');f=lp.margin_e if form=='e' else lp.margin_h
        t0=time.time();v,h=f(B,p,s,b,threads=1,ret=True);print('float margin',form,v,f'{time.time()-t0:.0f}s',flush=True)
        y=np.array(h.getSolution().col_value[:-1])
    Y=np.rint(y*UNIT).astype(np.int64)
    t0=time.time();mins,Fn,D=exact_check(B,Y,b,P,Sn)
    print('exact minimum slack u=0:',float(mins[0]),' u=1:',float(mins[1]),' F*N^6:',Fn,' D*N^3:',D,f'{time.time()-t0:.0f}s')
    ok=mins[0]>0 and mins[1]>0;print('CERTIFIED' if ok else 'FAILED',lab,ps,ss)
    if len(sys.argv)>5 and ok:
        json.dump(dict(set=name,bound=lab,p=ps,s=ss,N=N,UNIT=UNIT,templates=[list(map(list,b_)) for b_ in B['blocks']],
            rows=[[list(map(list,par)),list(map(list,ch)),list(z),int(Yv)] for (par,ch,z),Yv in zip(B['rows'],Y) if Yv!=0]),
            open(sys.argv[5],'w'))
