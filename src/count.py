import sys,os,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import gen
from math import comb
for n in range(1,9):
    T=[b for b in gen.templates(n) if len(b)==n]
    L=[len(gen.bnd(b)) for b in T]
    print(n,'templates',len(T),'boundary lengths',sorted(set(L)),flush=True)
