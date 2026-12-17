"""Parallel k-section for the threshold of one bound with the sparse LP form (margin_e).
usage: ksect.py SET lower|upper lo hi [rounds=2] [points=12]
Lower: feasible (tau >= 0) for p below the threshold. Upper: feasible above it."""
import sys,os,time,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,lp,sets
name,lab=sys.argv[1],sys.argv[2];b=1 if lab=='lower' else -1
lo,hi=float(sys.argv[3]),float(sys.argv[4]);rounds=int(sys.argv[5]) if len(sys.argv)>5 else 2;k=int(sys.argv[6]) if len(sys.argv)>6 else 12
B=lp.build(sets.get(name),False,16)
ok=lambda v: v is not None and v>=0
for r in range(rounds):
    t=time.time();ps=list(np.linspace(lo,hi,k+2)[1:-1]);res=lp.scan(B,b,ps,procs=k,form='e')
    print(name,lab,'round',r,' '.join(f'{p:.7f}:{v if v is None else round(v,8)}' for p,v in res),f'{time.time()-t:.0f}s',flush=True)
    if any(v is None for p,v in res): print('solver failures, stopping');break
    good=[p for p,v in res if ok(v)];bad=[p for p,v in res if not ok(v)]
    if b==1:
        if good: lo=max(good)
        if [p for p in bad if p>lo]: hi=min(p for p in bad if p>lo)
    else:
        if good: hi=min(good)
        if [p for p in bad if p<hi]: lo=max(p for p in bad if p<hi)
    print(name,lab,'bracket',f'{lo:.7f}',f'{hi:.7f}',flush=True)
json.dump(dict(set=name,bound=lab,lo=lo,hi=hi),open(f'results/ksect_{name}_{lab}.json','w'))
