"""LP thresholds with all templates of at most n sites. usage: scan_n.py n [allsites 0/1] [procs]"""
import sys,os,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import gen,lp
n=int(sys.argv[1]);alls=bool(int(sys.argv[2])) if len(sys.argv)>2 else False;pr=int(sys.argv[3]) if len(sys.argv)>3 else 32
blocks=gen.templates(n)
B=lp.build(blocks,alls,pr)
for b,name in((1,'lower'),(-1,'upper')):
    t=time.time();print(n,'allsites',alls,name,'%.7f'%lp.threshold(B,b,tol=5e-7),f'{time.time()-t:.0f}s',flush=True)
