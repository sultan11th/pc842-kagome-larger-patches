"""Reproduce #1058: its twelve templates, first deletion per child shape (7,336 columns, 7,200 rows), and the LP thresholds."""
import sys,os,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import gen,lp
o,ea,no,to,bd,si,fa=(0,0,0),(1,0,0),(0,1,0),(0,0,1),(0,1,-1),(1,-1,0),(1,0,-1)
TH=[(o,),(ea,),(o,to),(o,to,no),(o,bd,no),(o,to,bd,no),(o,to,no,ea),(o,to,si,ea),(o,si,fa,ea),(o,to,si,(1,-1,1),ea),(o,bd,no,fa,ea),(o,bd,no,fa,ea,(1,1,-1))]
blocks=[gen.canon(b) for b in TH]
print('distinct',len(set(blocks)),[len(gen.states_cache(b)[0]) for b in blocks])
for alls in (False,True):
    B=lp.build(blocks,alls)
    for b,name in((1,'lower'),(-1,'upper')):
        t=time.time();print('allsites',alls,name,'%.7f'%lp.threshold(B,b),f'{time.time()-t:.0f}s',flush=True)
    if not alls:
        print('margins at their witnesses', lp.margin(B,0.524190,0.808066,1), lp.margin(B,0.524790,0.807613,-1))
