import sys,os,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import gen,lp
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'repro.py')).read().split('print(')[0])
B=lp.build(blocks,False)
for us in ((0.,),(1.,),(0.,.5),(.5,1.)):
    print(us,'lower %.7f'%lp.threshold(B,1,us),'upper %.7f'%lp.threshold(B,-1,us),flush=True)
