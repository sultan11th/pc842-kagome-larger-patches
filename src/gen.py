"""Patch templates, exterior states and consistency rows for the overlapping pivotal-state LP of #1058, written anew.
Honeycomb sites are integer triples with sum 0 (A) or 1 (B), A joined to A+e_i, B to B-e_i. A patch is a connected set of sites.
Its boundary is the list of edges (site, outside neighbour) in site order, then axis order. A state labels the boundary ports by
exterior connectivity: 0 and 1 are the two marks (source and ghost), 2.. the other blocks, all in order of first appearance.
States are identified under the patch stabilizer (translations with sum 0 and coordinate permutations) and the mark swap.

Rows: for a parent H, a site v with K = H - v connected and K (up to symmetry) a template, and a child state z,
  m X_{K,z} - sum_w sum_{g in Stab(H)} sum_{partition pi of v} law_v(pi) [image of g.w is z] X_{H,w}
with m = |Stab(H)|. count[color][tag] collects the integer coefficients, tag 0 = no join, 1 = one pair, 2 = all three."""
from itertools import permutations
from functools import lru_cache
import numpy as np

AXES = tuple(permutations(range(3)))

def nbrs(x):
    d = 1 - 2 * sum(x)
    return [tuple(c + (a == i) * d for i, c in enumerate(x)) for a in range(3)]

def bnd(block):
    s = set(block)
    return [(x, y) for x in block for y in nbrs(x) if y not in s]

def connected(block):
    s = set(block)
    if not s: return False
    seen = {block[0]}; st = [block[0]]
    while st:
        x = st.pop()
        for y in nbrs(x):
            if y in s and y not in seen: seen.add(y); st.append(y)
    return len(seen) == len(s)

def images(block):
    """all (perm, shift) images of the set, as frozensets with the induced map"""
    out = []
    for ax in AXES:
        rot = [tuple(x[i] for i in ax) for x in block]
        m = min(rot)
        t = (0, 0, 0) if sum(m) == 0 else (1, 0, 0)
        sh = tuple(b - a for a, b in zip(m, t))
        out.append((ax, sh, frozenset(tuple(c + d for c, d in zip(x, sh)) for x in rot)))
    return out

def canon(block):
    """canonical representative: sorted tuple of the lexicographically least image"""
    return min(tuple(sorted(im)) for _, _, im in images(block))

def move(ax, sh, x):
    return tuple(x[i] + d for i, d in zip(ax, sh))

def alignments(src, dst):
    """port index maps: for each symmetry g with g(src) = dst, tuple p with dst boundary[k] = g(src boundary[p[k]])"""
    D = set(dst); bd = bnd(dst); out = []
    for ax in AXES:
        rot = [tuple(x[i] for i in ax) for x in src]
        m = min(rot); md = min(dst)
        sh = tuple(b - a for a, b in zip(m, md))
        if sum(sh): continue
        if {tuple(c + d for c, d in zip(x, sh)) for x in rot} != D: continue
        bs = [(move(ax, sh, a), move(ax, sh, b)) for a, b in bnd(src)]
        out.append(tuple(bs.index(e) for e in bd))
    return out

def templates(nmax, only=None):
    """all connected patches with at most nmax sites, up to symmetry (both colours of singleton)"""
    level = {canon(((0, 0, 0),)), canon(((1, 0, 0),))}
    out = sorted(level)
    for n in range(2, nmax + 1):
        new = set()
        for b in level:
            for x in b:
                for y in nbrs(x):
                    if y not in b: new.add(canon(b + (y,)))
        level = new; out += sorted(new, key=lambda b: b)
    return [b for b in out if only is None or b in only]

def normalize(w):
    nm = {}; out = []
    for l in w:
        if l not in nm:
            nm[l] = sum(k < 2 for k in nm) if l < 2 else 2 + sum(k >= 2 for k in nm)
        out.append(nm[l])
    return tuple(out)

def rgs(L):
    def rec(pre, nf):
        if len(pre) == L:
            if 0 in pre and 1 in pre: yield tuple(pre)
            return
        for l in range(nf + 1):
            pre.append(l); yield from rec(pre, max(nf, l + 1)); pre.pop()
    yield from rec([], 2)

def states(block):
    S = alignments(block, block)
    keys = set()
    for w in rgs(len(bnd(block))):
        keys.add(min(normalize(tuple(w[i] for i in p)) for p in S))
    return sorted(keys), S

GROUPS = ((), (0, 1), (0, 2), (1, 2), (0, 1, 2)); TAG = (0, 1, 1, 1, 2)

def rows_for(parent, child_of, idx, allsites=True):
    """rows contributed by one parent. child_of: canon -> template. idx: (template, state) -> column.
    Returns list of (child column, m, {(parent column, color, tag): count})"""
    pst, psym = states_cache(parent)
    m = len(psym); edges = bnd(parent); out = []; seen = set()
    for v in parent:
        rest = tuple(x for x in parent if x != v)
        if not connected(rest): continue
        c = canon(rest)
        if c not in child_of: continue
        if not allsites and c in seen: continue
        seen.add(c)
        child = child_of[c]
        al = alignments(rest, child)[0]
        loc = [(v, y) for y in nbrs(v)]
        legs = [(edges + loc).index(e) for e in loc]
        avail = edges + [e[::-1] for e in loc]
        brest = bnd(rest)
        exits = [avail.index(brest[k]) for k in al]
        cst, csym = states_cache(child)
        acc = {}
        color = sum(v)
        for w in pst:
            for p in psym:
                raw = tuple(w[i] for i in p)
                lab = raw + (10, 11, 12)
                for gi, grp in enumerate(GROUPS):
                    mg = {lab[legs[i]] for i in grp}
                    img = tuple(min(mg) if lab[i] in mg else lab[i] for i in exits)
                    if 0 in img and 1 in img:
                        z = min(normalize(tuple(img[i] for i in q)) for q in csym)
                        k = ((child, z), (parent, w), color, TAG[gi])
                        acc[k] = acc.get(k, 0) + 1
        byz = {}
        for (cz, pw, col, tag), n in acc.items():
            byz.setdefault(cz, {})[(pw, col, tag)] = n
        for z in cst:
            out.append(((child, z), m, byz.get((child, z), {})))
    return out

_sc = {}
def states_cache(b):
    if b not in _sc: _sc[b] = states(b)
    return _sc[b]
