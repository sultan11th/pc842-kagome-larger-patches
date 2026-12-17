"""thresholds for a named template set with a parallel grid. usage: run_set.py NAME"""
import sys,os,time,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,gen,lp,family,sets
name=sys.argv[1];bl=sets.get(name)
print(name,len(bl),'templates, sizes',[len(b) for b in bl],flush=True)
ALL=os.environ.get("ALLSITES","1")=="1";B=lp.build(bl,ALL,16);name+=("" if ALL else "_first")
out={}
for b,lab,lo,hi in((1,"lower",*map(float,os.environ.get("LO","0.52415 0.52435").split())),(-1,"upper",*map(float,os.environ.get("HI","0.52445 0.52480").split()))):
    t=time.time();res=lp.scan(B,b,list(np.linspace(lo,hi,12)),procs=12)
    print(lab,' '.join(f'{p:.5f}:{v if v is None else round(v,7)}' for p,v in res),flush=True)
    c=lp.crossing(res,b);out[lab]=c;print(name,lab,'crossing',c,f'{time.time()-t:.0f}s',flush=True)
json.dump(out,open(f'results/set_{name}.json','w'))
