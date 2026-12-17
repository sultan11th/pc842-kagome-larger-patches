# PC-842: kagome bond percolation, 0.524250 < p_c < 0.524592

**Y. Sultan Abylkairov** (Astana IT University). Research, code and writing assisted by Claude Code (Claude Opus 5.5).

Problem: [PC-842](https://openrsi.foundation/openrsi-physics/#commons/p/PC-842), the bond percolation threshold p_c of the
infinite kagome lattice. `certificates/` holds two exact integer certificates which prove

    0.524250 < p_c < 0.524592        (width 0.000342).

| bounds on p_c | width | source |
|---|---:|---|
| 0.522551 < p_c < 0.526490 | 0.003939 | Wierman (2017), quoted on the problem page |
| 0.523680100 <= p_c <= 0.525533999 | 0.001854 | issue #221, J. M. Nápoles-Duarte |
| p_c < 0.525475 | | issue #528, D. Hernandez |
| 0.524190 < p_c < 0.524790 | 0.000600 | issue #1058, R. Asagiri |
| **0.524250 < p_c < 0.524592** | **0.000342** | this work |

Both endpoints improve on #1058 (by 0.000060 and 0.000198). The interval contains the numerical estimate
0.52440499916744820(1) of Scullard and Jacobsen (2020), as quoted on the problem page. It is a partial result: p_c is
not determined.

## Method

The method is the one of #1058 (Ren Asagiri): the martini model (stars on the A sites of the honeycomb lattice) is
deformed into the kagome lattice, and a linear combination of consistency relations between the connectivity states of
small overlapping patches shows that the deformation cannot create or destroy percolation. The certificate is the vector of
multipliers. #1058 used 12 patch templates. Its proof works for any finite list of templates, and this work uses larger
lists:

| certificate | templates | columns (patch states) | rows | nonzero multipliers |
|---|---:|---:|---:|---:|
| #1058, both bounds | 12 | 7,336 | 7,200 | |
| lower, this work | 36 | 471,488 | 175,370 | 175,370 |
| upper, this work | 36 | 471,488 | 175,370 | 175,370 |

Both certificates use all 36 connected patches with at most 6 sites, up to translations and coordinate permutations: the
two singletons, every tree with 2 to 6 sites, and the hexagon (a patch with at most 5 sites cannot contain a cycle).
`proof.md` gives the complete argument with the method credited to #1058. The issue and the repository of #1058 could not
be reached any more on 2026-12-16 (UTC), so the argument is written out here in full rather than cited.

## Verification

```sh
python3 verify.py certificates/lower.json.gz      # about 19 s with 8 processes
python3 verify.py certificates/upper.json.gz      # about 19 s
```

`verify.py` uses the Python standard library only. From the template list in the certificate it rebuilds every patch state
and every consistency row, computes each transition twice (the label rule of #1058 and union-find on the ports, which
must agree), and checks in exact integer arithmetic that D > 0, that the martini phase F has the right sign, and that every
one of the slack values is strictly positive at both ends of the deformation. `check_output.txt` has its full output.

The certificates were also checked by
1. `src/certify.py`, the exact test of the search code (separate implementation of the matrices, same exact arithmetic),
2. a cross-check that rebuilds all rows with the functions of #1058's own `verify.py` (commit 1362295a) and runs the
   exact slack test of #1058.

The outputs of both are in `results/checks/`. The repository of #1058 is not reachable now and had no license file, so
neither its code nor the cross-check script, which follows that code closely, is included here.

## How it was found

1. **Reproduction.** A new generator (`src/gen.py`) gives exactly the 12 templates, orbit counts, 7,336 columns and 7,200
   rows of #1058, and an LP certificate at its witness p = 0.524190.
2. **More templates.** All connected patches with at most 5 sites plus the hexagon (18 templates) give 0.524225 and
   0.524647. Adding 6-site trees one at a time showed that the symmetric trees help the lower bound and others help the
   upper bound. Exact certificates along the way are in `results/earlier_certificates/`.
3. **Solver.** The linear programs grow to 471,488 columns. The HiGHS interior-point solver stalled on them, so two
   solvers were written for this work: a Mehrotra interior-point code with PARDISO factorization (`src/ipm.py`), which
   took 80 iterations of about 7 minutes each at this size (40 threads, about 37 GiB of memory), and a soft-min ascent
   (`src/smooth.py`, L-BFGS on a smoothed minimum of the slacks), which runs on a time budget of a few hours on one core
   but stops several millionths below the optimum. The soft-min ascent gave the intermediate certificates (see
   `log.md`), and the multipliers of both final certificates come from the interior-point code.
4. **Exact test.** The multipliers are rounded to integers over 10^12 and checked exactly at p and s with denominator 10^6.

Tried without gain: rows for every deletion site instead of the first one per child shape (same thresholds), splitting
the deformation interval (at most 3e-6), and discarding states whose blocks cross (same thresholds). Patches with 7
sites were not tried: each 7-site tree has 117,000 to 352,000 states, against at most 28,337 for 6 sites.

## Reproduce

Python 3.12 with NumPy and SciPy was used for the search (also highspy 1.16 and pypardiso 0.4.7 with MKL for the
interior-point code). The verifier needs only the standard library. The search starts from the earlier certificates
of set U3 (all patches with at most 5 sites, the hexagon and three 6-site trees). From the top folder:

```sh
gunzip -k results/earlier_certificates/cert_U3_lower.json.gz results/earlier_certificates/cert_U3_upper.json.gz
IPM_DELTA=1e-9 MAXIT=80 MKL_NUM_THREADS=40 OMP_NUM_THREADS=1 python3 src/ipm.py all6 lower 0.524250 40 results/earlier_certificates/cert_U3_lower.json
YFILE=results/ipm/all6_lower_0.524250.npy python3 src/certify.py all6 lower 0.524250 0.808020 lower.json
IPM_DELTA=1e-9 MAXIT=80 MKL_NUM_THREADS=40 OMP_NUM_THREADS=1 python3 src/ipm.py all6 upper 0.524592 40 results/earlier_certificates/cert_U3_upper.json
YFILE=results/ipm/all6_upper_0.524592.npy python3 src/certify.py all6 upper 0.524592 0.807763 upper.json
```

The two interior-point runs (80 iterations each) took 9.1 hours (lower) and 9.4 hours (upper) with 40 threads and about
37 GiB of memory each, while other runs shared the machine. PARDISO works in parallel, so an interior-point rerun can
differ in the last digits. Any multipliers that pass the exact test prove the same bound.

## Files

`certificates/` the two certificates, `verify.py` the verifier, `check_output.txt` its output, `proof.md` the argument,
`src/` the search code (`gen.py` patches, states and rows, `lp.py` the matrices, `sets.py` the template lists with `all6`
the final one, `certify.py` rounding and the exact test, `smooth.py` and `ipm.py` the solvers, `repro.py` the
reproduction of #1058, the rest exploratory), `results/checks/` the check outputs and solver logs of the two
certificates, `results/earlier_certificates/` certificates of smaller template lists, `log.md` the work log,
`trace/trajectory.md` the redacted AI session with timestamps.

## Credits and sources

- #1058, Ren Asagiri: the method, its encoding and its proof. This work applies them to larger patches. Repository
  renasagiri/pc842-kagome-percolation-two-sided at commit 1362295a28b0d78a0f2b89c9ee167136a3ed0bee (read on 2026-12-16,
  not reachable later).
- #221, José Manuel Nápoles-Duarte, and #528, Danilo Hernandez: the martini comparison and the earlier certified bounds.
- B. Bollobás and O. Riordan, Percolation on self-dual polygon configurations, arXiv:1001.4674, Corollary 2.3.
- Wierman (2017), Wierman, Yu and Huang (2015) and Scullard and Jacobsen (2020) are quoted from the problem page and from
  #1058. They were not opened for this work.

Text and data: CC BY 4.0. Code: Apache-2.0.
