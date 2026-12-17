#!/usr/bin/env python3
"""Exact verifier for the PC-842 certificates in certificates/ (kagome bond percolation).

usage: python3 verify.py CERT.json[.gz] [--procs K]

Standard library only. The certificate file gives the bound (lower or upper), the witness (p, s) as decimals with
denominator N = 10^6, the list of patch templates and the nonzero integer multipliers Y (y = Y / UNIT, UNIT = 10^12),
each attached to a row key (parent template, child template, child state). Nothing else is read from it.

The verifier
  1. checks that every template is a connected patch in canonical form, that no two are equivalent under the lattice
     symmetries, and that both singletons are present,
  2. enumerates all exterior states of every template (one column each) and rebuilds every consistency row: for each
     parent and each child shape obtained by deleting one site, the first deletion in site order giving that shape,
     and one row per child state,
  3. recomputes every transition twice, by the label rule (a join takes the minimum label) and independently by
     union-find on the ports, and stops if the two ever differ,
  4. checks with exact integers that D > 0, that the martini phase F has the sign required by the bound, and that every
     column of q - R(u)^T y is strictly positive at u = 0 and u = 1 (hence on [0, 1], since R is affine in u).
proof.md explains why this implies the stated bound on p_c."""
import sys, json, gzip, time, argparse
from itertools import permutations
from fractions import Fraction
from multiprocessing import Pool

AXES = tuple(permutations(range(3)))
GROUPS = ((), (0, 1), (0, 2), (1, 2), (0, 1, 2))   # the five partitions of a site's three ports, by the joined legs
TAG = (0, 1, 1, 1, 2)                              # law entry used: no join, one specified pair, all three
N = 10 ** 6
UNIT = 10 ** 12

# ---------------------------------------------------------------- lattice and patches
# Honeycomb sites are integer triples with coordinate sum 0 (colour A) or 1 (colour B). An A site x is joined to
# x + e_i and a B site x to x - e_i, i = 0, 1, 2 (axis order). Each honeycomb edge is one port of the kagome model.

def nbrs(x):
    d = 1 - 2 * sum(x)
    return [tuple(c + (a == i) * d for i, c in enumerate(x)) for a in range(3)]

def bnd(block):
    """boundary ports of a patch: edges (x, y) with x inside and y outside, in site order then axis order"""
    s = set(block)
    return [(x, y) for x in block for y in nbrs(x) if y not in s]

def connected(block):
    s = set(block)
    if not s or len(s) != len(block):
        return False
    seen = {block[0]}; st = [block[0]]
    while st:
        x = st.pop()
        for y in nbrs(x):
            if y in s and y not in seen:
                seen.add(y); st.append(y)
    return len(seen) == len(s)

def canon(block):
    """canonical form: over the six coordinate permutations, translate the least site to (0,0,0) or (1,0,0)
    (the translation keeps the colour), sort, and take the least result"""
    best = None
    for ax in AXES:
        rot = [tuple(x[i] for i in ax) for x in block]
        m = min(rot)
        t = (0, 0, 0) if sum(m) == 0 else (1, 0, 0)
        im = tuple(sorted(tuple(c + tc - mc for c, tc, mc in zip(x, t, m)) for x in rot))
        if best is None or im < best:
            best = im
    return best

def alignments(src, dst):
    """for each lattice symmetry g (coordinate permutation then colour-preserving translation) with g(src) = dst,
    the tuple p with: boundary port k of dst is the image of boundary port p[k] of src"""
    D = set(dst); bd = bnd(dst); out = []
    for ax in AXES:
        rot = [tuple(x[i] for i in ax) for x in src]
        sh = tuple(b - a for a, b in zip(min(rot), min(dst)))
        if sum(sh):
            continue
        if {tuple(c + d for c, d in zip(x, sh)) for x in rot} != D:
            continue
        mv = lambda x: tuple(x[i] + d for i, d in zip(ax, sh))
        bs = [(mv(a), mv(b)) for a, b in bnd(src)]
        out.append(tuple(bs.index(e) for e in bd))
    return out

# ---------------------------------------------------------------- states
# A state of a patch lists, for each boundary port, its block in the exterior partition. 0 and 1 are the two marked
# blocks (source a and ghost g), 2, 3, ... the others. normalize() renames by order of first appearance, keeping the
# marks apart from the others and treating the two marks alike (the mark swap). A state is identified with the least
# normalized image under the stabilizer of the patch.

def normalize(w):
    nm = {}; out = []
    for l in w:
        if l not in nm:
            nm[l] = sum(k < 2 for k in nm) if l < 2 else 2 + sum(k >= 2 for k in nm)
        out.append(nm[l])
    return tuple(out)

def rgs(L):
    """all labellings of L ports in which both marks occur (restricted growth strings over labels 0, 1, 2, ...)"""
    def rec(pre, nf):
        if len(pre) == L:
            if 0 in pre and 1 in pre:
                yield tuple(pre)
            return
        for l in range(nf + 1):
            pre.append(l); yield from rec(pre, max(nf, l + 1)); pre.pop()
    yield from rec([], 2)

_cache = {}
def states(block):
    if block not in _cache:
        S = alignments(block, block)
        keys = {min(normalize(tuple(w[i] for i in p)) for p in S) for w in rgs(len(bnd(block)))}
        _cache[block] = (sorted(keys), S)
    return _cache[block]

# ---------------------------------------------------------------- transitions

def transfer_labels(raw, legs, exits, grp):
    """label rule: the joined legs merge their blocks into the least label, fresh ports of v carry 10, 11, 12"""
    lab = raw + (10, 11, 12)
    mg = {lab[legs[i]] for i in grp}
    return tuple(min(mg) if lab[i] in mg else lab[i] for i in exits)

def transfer_unionfind(raw, legs, exits, grp):
    """independent rule: union-find on the ports. Ports 0..L-1 carry the exterior blocks of the parent, ports L, L+1, L+2
    are the three fresh ports of v. Returns the child labelling (marks 0 and 1 by their source, others by order of
    first appearance) or None if the marks meet or one of them does not reach the child boundary."""
    L = len(raw); par = list(range(L + 3))
    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    def union(i, j):
        i, j = find(i), find(j)
        if i != j:
            par[max(i, j)] = min(i, j)
    first = {}
    for i, l in enumerate(raw):
        if l in first: union(i, first[l])
        else: first[l] = i
    for a in grp:
        for b in grp:
            union(legs[a], legs[b])
    ra, rg = find(first[0]), find(first[1])
    if ra == rg:
        return None
    roots = [find(i) for i in exits]
    if ra not in roots or rg not in roots:
        return None
    names = {ra: 0, rg: 1}; out = []
    for r in roots:
        if r not in names:
            names[r] = 2 + sum(v >= 2 for v in names.values())
        out.append(names[r])
    return tuple(out)

def parent_rows(parent):
    """rows of one parent: dict (child, z) -> (m, {(w, colour, tag): count})"""
    pst, psym = states(parent)
    m = len(psym); edges = bnd(parent); seen = set(); out = {}
    for v in parent:
        rest = tuple(x for x in parent if x != v)
        if not connected(rest):
            continue
        c = canon(rest)
        if c not in TSET or c in seen:
            continue
        seen.add(c)
        child = c
        al = alignments(rest, child)[0]
        loc = [(v, y) for y in nbrs(v)]
        legs = [(edges + loc).index(e) for e in loc]
        avail = edges + [e[::-1] for e in loc]
        brest = bnd(rest)
        exits = [avail.index(brest[k]) for k in al]
        cst, csym = states(child)
        colour = sum(v)
        acc = {z: {} for z in cst}
        for w in pst:
            for p in psym:
                raw = tuple(w[i] for i in p)
                for gi, grp in enumerate(GROUPS):
                    img = transfer_labels(raw, legs, exits, grp)
                    uf = transfer_unionfind(raw, legs, exits, grp)
                    active = 0 in img and 1 in img
                    if active != (uf is not None) or (active and normalize(img) != normalize(uf)):
                        raise SystemExit(f'transition mismatch: parent {parent} site {v} state {w} group {grp}')
                    if active:
                        z = min(normalize(tuple(img[i] for i in q)) for q in csym)
                        k = (w, colour, TAG[gi])
                        acc[z][k] = acc[z].get(k, 0) + 1
        for z in cst:
            out[(child, z)] = (m, acc[z])
    return out

def contribution(parent):
    """accumulate Y times the row entries of one parent, only rows with a nonzero multiplier.
    Returns parent, number of rows, {column: [E, A0, A1, A2, B0, B1, B2]} with E the child-indicator part and
    A_t, B_t the transition counts of colour A or B with law entry t, all multiplied by Y"""
    rows = parent_rows(parent); acc = {}
    for (child, z), (m, terms) in rows.items():
        Y = YMAP.get((parent, child, z), 0)
        if not Y:
            continue
        a = acc.setdefault((child, z), [0] * 7); a[0] += m * Y
        for (w, colour, tag), n in terms.items():
            a = acc.setdefault((parent, w), [0] * 7); a[1 + 3 * colour + tag] += n * Y
    return parent, [(parent, ch, z) for (ch, z) in rows], acc

# ---------------------------------------------------------------- laws and the exact test

def laws(P, Sn):
    """numerators over N^3 of the triangle law T(p) and the star law S(s), entries (none, one specified pair, all)"""
    q = N - P; r = N - Sn
    T = (q ** 3, P * q * q, 3 * P * P * N - 2 * P ** 3)
    S = (r ** 3 + 3 * Sn * r * r, Sn * Sn * r, Sn ** 3)
    assert T[0] + 3 * T[1] + T[2] == N ** 3 and S[0] + 3 * S[1] + S[2] == N ** 3
    return T, S

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cert'); ap.add_argument('--procs', type=int, default=8)
    a = ap.parse_args()
    t0 = time.time()
    op = gzip.open if a.cert.endswith('.gz') else open
    with op(a.cert, 'rt') as f:
        c = json.load(f)
    assert c['N'] == N and c['UNIT'] == UNIT
    b = {'lower': 1, 'upper': -1}[c['bound']]
    P = int(round(float(c['p']) * N)); Sn = int(round(float(c['s']) * N))
    assert f'{P / N:.6f}' == f"{float(c['p']):.6f}" and f'{Sn / N:.6f}' == f"{float(c['s']):.6f}"
    blocks = [tuple(tuple(x) for x in t) for t in c['templates']]
    for t in blocks:
        assert connected(t), f'not connected: {t}'
        assert canon(t) == t, f'not canonical: {t}'
    assert len(set(blocks)) == len(blocks), 'repeated template'
    A1, B1 = ((0, 0, 0),), ((1, 0, 0),)
    assert A1 in blocks and B1 in blocks, 'a singleton is missing'
    global TSET, YMAP
    TSET = set(blocks)
    YMAP = {}
    for par, ch, z, Y in c['rows']:
        k = (tuple(map(tuple, par)), tuple(map(tuple, ch)), tuple(z))
        assert k not in YMAP and isinstance(Y, int) and Y != 0
        YMAP[k] = Y
    print(f"certificate {a.cert}: {c['bound']} bound, p = {c['p']}, s = {c['s']}, {len(blocks)} templates, "
          f"{len(YMAP)} nonzero multipliers", flush=True)
    cols = {}
    for t in blocks:
        for w in states(t)[0]:
            cols[(t, w)] = [0] * 7
    print(f'{len(cols)} columns (exterior states)', flush=True)
    keys = set()
    with Pool(a.procs) as pool:
        for parent, rk, acc in pool.imap_unordered(contribution, sorted(blocks, key=len, reverse=True)):
            keys.update(rk)
            for col, v in acc.items():
                tgt = cols[col]
                for i in range(7):
                    tgt[i] += v[i]
    print(f'{len(keys)} rows rebuilt, all transitions agree under both rules, {time.time() - t0:.0f} s', flush=True)
    missing = [k for k in YMAP if k not in keys]
    assert not missing, f'{len(missing)} multipliers on rows that do not exist, e.g. {missing[0]}'
    T, S = laws(P, Sn)
    F = 3 * Sn ** 2 * (T[1] + T[2]) * N - Sn ** 3 * T[2] - N ** 6          # F * N^6
    d = T[1] + T[2] - S[1] - S[2]; e = d + T[1] - S[1]; D = d - e           # times N^3
    assert D > 0, 'D is not positive'
    assert (F < 0) if b == 1 else (F > 0), 'the martini phase has the wrong sign'
    print(f'martini phase F = {F} / N^6 ({"negative" if F < 0 else "positive"}), D = {D} / N^3 > 0', flush=True)
    free, wired = (A1, (0, 1, 2)), None
    for w in states(A1)[0]:
        if len(set(w)) == 2:
            assert wired is None; wired = (A1, w)
    assert free in cols and wired is not None
    ok = True
    for u, la in ((0, S), (1, T)):
        worst = None; arg = None
        for col, v in cols.items():
            qc = -b * d if col == free else (-b * e if col == wired else 0)
            rty = v[0] * N ** 3 - sum(la[g] * v[1 + g] + T[g] * v[4 + g] for g in range(3))
            val = qc * UNIT * N ** 3 - D * rty                             # slack * UNIT * N^3 * D
            if worst is None or val < worst:
                worst, arg = val, col
        mn = Fraction(worst, UNIT * N ** 3 * D)
        print(f'u = {u}: minimum slack {float(mn):.6e} (column {arg[0]} state {arg[1]})', flush=True)
        ok = ok and worst > 0
    if not ok:
        print('FAILED'); sys.exit(1)
    print(f"VERIFIED: p_c {'>' if b == 1 else '<'} {c['p']}  (strict slack on all {len(cols)} columns at u = 0 and u = 1, "
          f'{time.time() - t0:.0f} s)')

if __name__ == '__main__':
    main()
