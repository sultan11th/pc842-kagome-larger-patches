"""Connected subsets of a window of hexagons, up to symmetry, with boundary length and state count."""
import sys,os,time,itertools;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import gen
def hexagon(a):   # the six sites around the face whose A site with smallest... built from an A site a: a, a+e0, a+e0-e2?
    x=a;out=[x]
    # walk around: A->B via +e0, B->A via -e1, A->B via +e2, B->A via -e0, A->B via +e1, back via -e2
    for ax,sg in((0,1),(1,-1),(2,1),(0,-1),(1,1),(2,-1)):
        x=tuple(c+(i==ax)*sg for i,c in enumerate(x));out.append(x)
    assert out[-1]==a,out;return out[:-1]
def window(faces):
    s=set()
    for a in faces: s|=set(hexagon(a))
    return sorted(s)
def subsets(W,maxL=99,minsize=1):
    seen={}
    for k in range(minsize,len(W)+1):
        for sub in itertools.combinations(W,k):
            if not gen.connected(sub): continue
            c=gen.canon(sub)
            if c in seen: continue
            L=len(gen.bnd(c))
            if L<=maxL: seen[c]=L
    return seen
if __name__=='__main__':
    h=hexagon((0,0,0));print('hexagon',h,gen.connected(tuple(h)),len(gen.bnd(tuple(h))))
    # neighbouring face sharing the edge between two of its sites
    for cand in [(1,-1,0),(1,0,-1),(0,1,-1),(-1,1,0),(-1,0,1),(0,-1,1)]:
        W=window([(0,0,0),cand]);print(cand,len(W),len(gen.bnd(tuple(W))))
