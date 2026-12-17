"""LP thresholds for #1058's templates plus compact subsets of two fused hexagons (boundary length = number of sites for
7 to 9 sites, and the full 10-site window). usage: family.py maxsize [allsites] [procs]"""
import sys,os,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import gen,lp,window
o,ea,no,to,bd,si,fa=(0,0,0),(1,0,0),(0,1,0),(0,0,1),(0,1,-1),(1,-1,0),(1,0,-1)
TH=[(o,),(ea,),(o,to),(o,to,no),(o,bd,no),(o,to,bd,no),(o,to,no,ea),(o,to,si,ea),(o,si,fa,ea),(o,to,si,(1,-1,1),ea),(o,bd,no,fa,ea),(o,bd,no,fa,ea,(1,1,-1))]
def blocks(maxsize):
    B=[gen.canon(b) for b in TH]
    S=window.subsets(window.window([(0,0,0),(1,-1,0)]))
    extra=sorted([b for b,L in S.items() if 7<=len(b)<=maxsize and (L==len(b) or len(b)==10)],key=len)
    return B+[b for b in extra if b not in B]
if __name__=='__main__':
    n=int(sys.argv[1]);alls=bool(int(sys.argv[2])) if len(sys.argv)>2 else True;pr=int(sys.argv[3]) if len(sys.argv)>3 else 16
    bl=blocks(n);print('templates',[(len(b),len(gen.bnd(b))) for b in bl[12:]],flush=True)
    B=lp.build(bl,alls,pr)
    for b,name in((1,'lower'),(-1,'upper')):
        t=time.time();print('family',n,name,'%.7f'%lp.threshold(B,b,lo=0.5240,hi=0.5250,tol=3e-7),f'{time.time()-t:.0f}s',flush=True)
