"""margin gain of adding each candidate template to a base set, at fixed test points. usage: greedy.py BASE size pl pu"""
import sys,os,time,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import multiprocessing as mp,gen,lp,sets
base=sets.get(sys.argv[1]);n=int(sys.argv[2]);pl,pu=float(sys.argv[3]),float(sys.argv[4])
cands=[b for b in gen.templates(n) if len(b)==n and b not in base]
def job(a):
    i,b=a;bl=base+[b] if i>=0 else base
    B=lp.build(bl,False,1)
    lo=lp.margin_h(B,pl,lp.scrit(pl),1,threads=1);up=lp.margin_h(B,pu,lp.scrit(pu),-1,threads=1)
    return i,len(B['cols']),lo,up
if __name__=='__main__':
    with mp.get_context('fork').Pool(len(cands)+1) as P:
        for i,nc,lo,up in P.imap_unordered(job,[(-1,None)]+list(enumerate(cands))):
            print(i,(cands[i] if i>=0 else 'base'),nc,lo,up,flush=True)
