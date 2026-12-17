"""named template sets"""
import gen,family
def get(name):
    bl=family.blocks(6)
    def add(L):
        for b in L:
            if b not in bl: bl.append(b)
    if name=='T1058': return bl
    add(gen.templates(5))
    if name=='A': return bl
    if name=='A7': add(family.blocks(7)); return bl
    if name=='all6': return gen.templates(6)
    raise KeyError(name)
SIX=None
def six(idx):
    global SIX
    if SIX is None: SIX=[b for b in gen.templates(6) if len(b)==6 and b not in get('A')]
    return get('A')+[SIX[i] for i in idx]
_old=get
def get(name):
    if name=='L3': return six([7,9,11])
    if name=='U3': return six([14,12,6])
    if name=='L6': return six([7,9,11,15,3,13])
    if name=='U6': return six([14,12,6,1,0,13])
    if name=='LS': return six([14,12,6,7,9,11,15,3])
    return _old(name)
