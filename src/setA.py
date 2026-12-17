"""#1058's templates plus all patches of at most 5 sites (A), plus hexagon-with-pendant shapes (A7). usage: setA.py A|A7"""
import sys,os,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import gen,lp,family
which=sys.argv[1]
bl=family.blocks(6)
for b in gen.templates(5):
    if b not in bl: bl.append(b)
if which=='A7':
    bl+= [b for b in family.blocks(7) if b not in bl]
print(which,len(bl),'templates',flush=True)
B=lp.build(bl,True,16)
for b,name in((1,'lower'),(-1,'upper')):
    t=time.time();print(which,name,'%.7f'%lp.threshold(B,b,lo=0.5240,hi=0.5250,tol=3e-7),f'{time.time()-t:.0f}s',flush=True)
