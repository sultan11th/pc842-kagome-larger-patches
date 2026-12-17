"""Cyclic order of the boundary ports around a patch, and the planarity filter for states.
Honeycomb sites x (integer triples, sum 0 = A, sum 1 = B) sit at P(x) = sum_i x_i v_i with v_i unit vectors at 90, 210
and 330 degrees, so A-B bonds have directions v_i. The boundary ports are walked around the patch (each port's outer end
treated as a leaf). A state is kept when, for one choice of the ghost mark (0 or 1), all other blocks (the source block
and the unmarked blocks) are pairwise non-crossing in this cyclic order."""
import math
from functools import lru_cache
import gen
V=[(math.cos(math.radians(a)),math.sin(math.radians(a))) for a in (90,210,330)]
def pos(x): return (sum(c*v[0] for c,v in zip(x,V)),sum(c*v[1] for c,v in zip(x,V)))

@lru_cache(None)
def order(block):
    S=set(block);ports=gen.bnd(block);pidx={e:i for i,e in enumerate(ports)}
    def ang(w,y):
        a,b=pos(w),pos(y);return math.atan2(b[1]-a[1],b[0]-a[0])
    rot={w:sorted(gen.nbrs(w),key=lambda y:ang(w,y)) for w in block}   # counterclockwise
    start=ports[0];cur=start;out=[]
    for _ in range(10*len(block)+10):
        u,w=cur
        if w not in S:                      # along a port to its leaf: record it and turn back
            out.append(pidx[(u,w)]);cur=(w,u);u,w=cur
        r=rot[w];k=r.index(u);t=r[(k+1)%3];cur=(w,t)
        if cur==start: break
    assert sorted(out)==list(range(len(ports))),(block,out)
    return tuple(out)

def noncrossing(seq,skip):
    """seq: labels in cyclic order. True if blocks other than `skip` are pairwise non-crossing"""
    labs=sorted(set(seq)-{skip})
    for i,x in enumerate(labs):
        for y in labs[i+1:]:
            sub=[l for l in seq if l in (x,y)]
            comp=[l for k,l in enumerate(sub) if l!=sub[k-1]]   # cyclic run compression
            if len(comp)>2: return False
    return True

def planar(block,w):
    o=order(block);seq=[w[i] for i in o]
    return noncrossing(seq,0) or noncrossing(seq,1)
