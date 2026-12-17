"""Floating-point LP for the certificate of #1058 and its extensions. build() makes the integer coefficient matrices once,
margin() tests a parameter point: max tau s.t. R(u)^T y + tau <= q for every u in the given list (one shared y), tau <= 1.
A positive tau means a certificate exists (up to rounding). Lower bound: sign b=+1 and phase F<0, upper: b=-1 and F>0."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np, time, sys
from scipy.sparse import coo_matrix, csr_matrix, vstack, hstack
from scipy.optimize import linprog, brentq
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen

def T(p): return np.array([(1 - p)**3, p * (1 - p)**2, 3 * p**2 - 2 * p**3])
def S(s): return np.array([(1 - s)**3 + 3 * s * (1 - s)**2, s**2 * (1 - s), s**3])
def F(p, s):
    t = T(p); return 3 * s**2 * (t[1] + t[2]) - s**3 * t[2] - 1
def scrit(p): return brentq(lambda s: F(p, s), 0.5, 1.0, xtol=1e-15)

def _rows(a):
    par, child_of, allsites = a
    return gen.rows_for(par, child_of, None, allsites)

def build(blocks, allsites=True, procs=1, planar_only=None):
    t = time.time()
    child_of = {gen.canon(b): b for b in blocks}
    cols = [(b, w) for b in blocks for w in gen.states_cache(b)[0]]
    idx = {c: i for i, c in enumerate(cols)}
    if procs > 1:
        with Pool(procs) as P: res = P.map(_rows, [(b, child_of, allsites) for b in blocks], chunksize=1)
    else: res = [_rows((b, child_of, allsites)) for b in blocks]
    E = [[], [], []]; N = {(c, g): [[], [], []] for c in (0, 1) for g in (0, 1, 2)}; r = 0; rkeys = []
    for par, rows in zip(blocks, res):
        for cz, m, terms in rows:
            rkeys.append((par, cz[0], cz[1]))
            E[0].append(r); E[1].append(idx[cz]); E[2].append(m)
            for (pw, col, tag), n in terms.items():
                L = N[(col, tag)]; L[0].append(r); L[1].append(idx[pw]); L[2].append(n)
            r += 1
    sh = (r, len(cols))
    M = {'E': coo_matrix((E[2], (E[0], E[1])), shape=sh).tocsr()}
    for k, L in N.items(): M[k] = coo_matrix((L[2], (L[0], L[1])), shape=sh).tocsr()
    free = idx[(blocks[0], (0, 1, 2))]
    wired = [i for i, (b, w) in enumerate(cols) if b == blocks[0] and len(set(w)) == 2][0]
    nz = abs(M['E'])
    for k in N: nz = nz + abs(M[k])
    live = np.flatnonzero(np.asarray(nz.sum(axis=0)).ravel() > 0)
    if planar_only is None: planar_only = os.environ.get('PLANAR', '0') == '1'
    if planar_only:
        import planar
        keep = np.array([planar.planar(b, w) for b, w in cols])
        print(f'planar filter keeps {int(keep.sum())} of {len(cols)} columns')
        live = live[keep[live]]
    live = np.union1d(live, [free, wired])
    for k in M: M[k] = M[k][:, live]
    pos = {int(c): i for i, c in enumerate(live)}
    free, wired = pos[free], pos[wired]; cols = [cols[i] for i in live]
    print(f'dropped {sh[1]-len(live)} empty columns')
    sh = (sh[0], len(live))
    print(f'built {len(blocks)} templates, {sh[1]} columns, {sh[0]} rows, {time.time()-t:.0f}s', flush=True)
    return dict(M=M, cols=cols, free=free, wired=wired, blocks=blocks, rows=rkeys)

def R(B, p, s, u):
    lt, ls = T(p), S(s); la = (1 - u) * ls + u * lt; M = B['M']
    out = M['E'].astype(float)
    for g in range(3): out = out - la[g] * M[(0, g)] - lt[g] * M[(1, g)]
    return out

def qvec(B, p, s, b):
    lt, ls = T(p), S(s); d = lt[1] + lt[2] - ls[1] - ls[2]; e = d + lt[1] - ls[1]; D = d - e
    q = np.zeros(len(B['cols'])); q[B['free']] = -b * d / D; q[B['wired']] = -b * e / D
    return q, D

def margin(B, p, s, b, us=(0., 1.), method='highs-ipm', ret=False):
    q, D = qvec(B, p, s, b); nr = B['M']['E'].shape[0]; nc = len(q)
    A = vstack([hstack([R(B, p, s, u).T, np.ones((nc, 1))]) for u in us]).tocsr()
    rhs = np.concatenate([q] * len(us))
    c = np.zeros(nr + 1); c[-1] = -1
    r = linprog(c, A_ub=A, b_ub=rhs, bounds=[(None, None)] * nr + [(None, 1)], method=method)
    if r.status != 0: return (None, r) if ret else None
    return (-r.fun, r) if ret else -r.fun

def threshold(B, b, us=(0., 1.), lo=0.5235, hi=0.5255, tol=2e-7):
    """lower (b=1): largest p with margin>0 at s=scrit(p); upper (b=-1): smallest such p"""
    f = lambda p: margin(B, p, scrit(p), b, us)
    good = lambda v: v is not None and v > 0
    if b == 1:   # feasible for small p
        assert good(f(lo))
        while hi - lo > tol:
            m = (lo + hi) / 2
            if good(f(m)): lo = m
            else: hi = m
        return lo
    assert good(f(hi))
    while hi - lo > tol:
        m = (lo + hi) / 2
        if good(f(m)): hi = m
        else: lo = m
    return hi

def margin_h(B, p, s, b, us=(0., 1.), solver='ipm', threads=8, verbose=False, ret=False, ybound=None, time_limit=None):
    """same LP through highspy (solver: ipm, hipo, simplex, pdlp)"""
    import highspy
    q, D = qvec(B, p, s, b); nr = B['M']['E'].shape[0]; nc = len(q)
    A = vstack([hstack([R(B, p, s, u).T, np.ones((nc, 1))]) for u in us]).tocsc()
    rhs = np.concatenate([q] * len(us))
    h = highspy.Highs(); h.setOptionValue('output_flag', verbose)
    h.setOptionValue('solver', solver); h.setOptionValue('threads', threads)
    h.setOptionValue('run_crossover', 'off')
    lp_ = highspy.HighsLp(); lp_.num_col_ = nr + 1; lp_.num_row_ = A.shape[0]
    c = np.zeros(nr + 1); c[-1] = -1; lp_.col_cost_ = c
    yb = highspy.kHighsInf if ybound is None else ybound
    lb = np.full(nr + 1, -yb); lb[-1] = -highspy.kHighsInf; lp_.col_lower_ = lb
    ub = np.full(nr + 1, yb); ub[-1] = 1; lp_.col_upper_ = ub
    lp_.row_lower_ = np.full(A.shape[0], -highspy.kHighsInf); lp_.row_upper_ = rhs
    lp_.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp_.a_matrix_.start_ = A.indptr; lp_.a_matrix_.index_ = A.indices; lp_.a_matrix_.value_ = A.data
    if time_limit: h.setOptionValue('time_limit', float(time_limit))
    h.passModel(lp_); h.run()
    st = h.getModelStatus()
    if st != highspy.HighsModelStatus.kOptimal: return (None, h) if ret else None
    v = -h.getInfo().objective_function_value
    return (v, h) if ret else v

_GB = None; _FORM = 'h'
def _mh(a):
    p, b, solver = a
    f = margin_e if _FORM == 'e' else margin_h
    v = f(_GB, p, scrit(p), b, solver=solver, threads=1)
    return p, v

def scan(B, b, ps, procs=24, solver='ipm', form='h'):
    """margins at many p in parallel (fork shares B). returns sorted list of (p, margin or None)"""
    global _GB, _FORM; _GB = B; _FORM = form
    import multiprocessing as mp
    with mp.get_context('fork').Pool(min(procs, len(ps))) as P:
        out = P.map(_mh, [(p, b, solver) for p in ps], chunksize=1)
    return sorted(out)

def crossing(res, b):
    """p where the margin changes sign, by linear interpolation between the bracketing grid points"""
    good = [(p, v) for p, v in res if v is not None]
    for (p0, v0), (p1, v1) in zip(good, good[1:]):
        if (v0 > 0) != (v1 > 0): return p0 + (p1 - p0) * v0 / (v0 - v1)
    return None

def margin_p(B, p, s, b, us=(0., 1.), solver='ipm', threads=1, verbose=False, ret=False, time_limit=None):
    """primal form of the same LP: min sum_u q.X_u + sig, sum_u R_u X_u = 0, sum_u 1.X_u + sig = 1, X, sig >= 0.
    Its optimum equals the margin. y is read from the row duals of the equality rows."""
    import highspy
    q, D = qvec(B, p, s, b); nr = B['M']['E'].shape[0]; nc = len(q); k = len(us)
    A = vstack([hstack([R(B, p, s, u) for u in us] + [coo_matrix((nr, 1))]),
                csr_matrix(np.ones((1, k * nc + 1)))]).tocsc()
    h = highspy.Highs(); h.setOptionValue('output_flag', verbose)
    h.setOptionValue('solver', solver); h.setOptionValue('threads', threads)
    h.setOptionValue('run_crossover', 'off')
    if time_limit: h.setOptionValue('time_limit', float(time_limit))
    lp_ = highspy.HighsLp(); lp_.num_col_ = k * nc + 1; lp_.num_row_ = nr + 1
    lp_.col_cost_ = np.concatenate([q] * k + [[1.0]])
    lp_.col_lower_ = np.zeros(k * nc + 1); lp_.col_upper_ = np.full(k * nc + 1, highspy.kHighsInf)
    rb = np.zeros(nr + 1); rb[-1] = 1; lp_.row_lower_ = rb; lp_.row_upper_ = rb.copy()
    lp_.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp_.a_matrix_.start_ = A.indptr; lp_.a_matrix_.index_ = A.indices; lp_.a_matrix_.value_ = A.data
    h.passModel(lp_); h.run()
    if h.getModelStatus() != highspy.HighsModelStatus.kOptimal: return (None, h) if ret else None
    v = h.getInfo().objective_function_value
    return (v, h) if ret else v

def margin_e(B, p, s, b, us=(0., 1.), eps=1e-8, solver='ipm', threads=1, verbose=False, ret=False, time_limit=None, ybound=None):
    """sparse form: R_u^T y <= q - eps on every column, and R_u^T y + tau <= q - eps on the two singleton A columns,
    maximize tau <= 1. tau > 0 iff a certificate with slack at least eps exists (tau measures the singleton slack)."""
    import highspy
    q, D = qvec(B, p, s, b); nr = B['M']['E'].shape[0]; nc = len(q)
    tcol = np.zeros((nc, 1)); tcol[B['free']] = 1; tcol[B['wired']] = 1
    A = vstack([hstack([R(B, p, s, u).T, csr_matrix(tcol)]) for u in us]).tocsc()
    rhs = np.concatenate([q - eps] * len(us))
    h = highspy.Highs(); h.setOptionValue('output_flag', verbose)
    h.setOptionValue('solver', solver); h.setOptionValue('threads', threads)
    h.setOptionValue('run_crossover', 'off')
    if time_limit: h.setOptionValue('time_limit', float(time_limit))
    lp_ = highspy.HighsLp(); lp_.num_col_ = nr + 1; lp_.num_row_ = A.shape[0]
    c = np.zeros(nr + 1); c[-1] = -1; lp_.col_cost_ = c
    yb = highspy.kHighsInf if ybound is None else ybound
    lb = np.full(nr + 1, -yb); lb[-1] = -highspy.kHighsInf; lp_.col_lower_ = lb
    ub = np.full(nr + 1, yb); ub[-1] = 1; lp_.col_upper_ = ub
    lp_.row_lower_ = np.full(A.shape[0], -highspy.kHighsInf); lp_.row_upper_ = rhs
    lp_.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp_.a_matrix_.start_ = A.indptr; lp_.a_matrix_.index_ = A.indices; lp_.a_matrix_.value_ = A.data
    h.passModel(lp_); h.run()
    st = h.getModelStatus()
    if st == highspy.HighsModelStatus.kInfeasible: return (-1.0, h) if ret else -1.0
    if st != highspy.HighsModelStatus.kOptimal: return (None, h) if ret else None
    v = -h.getInfo().objective_function_value
    return (v, h) if ret else v
