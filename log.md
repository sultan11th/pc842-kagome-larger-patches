# PC-842 work log (times in UTC in sections 1 to 3, in Astana time, UTC+5, from section 4 on)

Started 2026-12-16T11:38:48Z. Same Claude Code session as the author's earlier problems. The trajectory for this problem starts at the
user's message approving PC-842 ("I approve the plan"). From that message on, the model is Claude Opus 5.5 (before it, Claude Fable 5.2).

## 1. Starting point
- Accepted results: #221 (0.523680100 <= p_c <= 0.525533999, grade A), #528 (p_c < 0.525475, B),
  #1058 (0.524190 < p_c < 0.524790, A, 2026-12-15). No checking program, reviewed by hand.

## 2. Reproduction (2026-12-16, from 11:38 UTC)
- #1058 (renasagiri/pc842-kagome-percolation-two-sided at 1362295a): `sha256sum -c` OK, `verify.py --audit` passes (1 s).
- `src/gen.py`, `src/lp.py` (written anew): same 12 templates give the same state counts (7,336 columns, 7,200 rows).
  Floating LP limits of that set: lower 0.5241981, upper 0.5247764 (`src/repro.py`, `results/repro.txt`).
- All site deletions instead of the first per child shape: 19,138 rows, same limits.
- Separate multipliers on parts of the u interval: at most about 3e-6 gain (`results/split.txt`).
- All templates of at most 5 sites (no hexagon): no certificate even at 0.5235. Loops (the hexagon) are essential.
- All templates of at most 6 sites: 471,488 columns, the LP is slow (first solve over 20 min).
- Next: #1058's set plus compact subsets of two fused hexagons (`src/family.py`).

## 3. Larger template sets (floating LP, HiGHS IPX without crossover via highspy 1.16.1 in .venv)
- Fix: states of a largest patch with no active transition give empty columns. They are dropped (the inequality
  does not involve them). Without this the strict-slack LP is infeasible for any set with such patches.
- scipy's highs-ipm runs crossover, which made 31k-column LPs take over 20 min. IPX without crossover: about 60 s.
- Crossing points (linear interpolation of the margin on a 12-point grid), first-deletion rows:
  | set | templates | columns | lower | upper |
  |---|---:|---:|---:|---:|
  | #1058 (T1058) | 12 | 7,336 | 0.5241981 | 0.5247764 |
  | T1058 + hexagon with pendant | 14 | 12,190 | 0.5241982 | 0.5247759 |
  | A = T1058 + all patches of at most 5 sites | 18 | 31,462 | 0.5242265 | 0.5246457 |
  | A + hexagon with pendant (A7) | 20 | 36,316 | 0.5242257 | 0.5246469 |
  All-site rows give the same values as first-deletion rows for A. Differences around 1e-6 are solver noise.
- Running: all patches of at most 6 sites (36 templates, 471,488 columns, 175,370 rows).

## 4. Certified improvement and solver trouble (2026-12-16, Astana time UTC+5)
- U3 = set A + 6-site trees 14, 12, 6 (21 templates, 116,473 columns): float crossings 0.5242328 and 0.5246142 (33 min).
- Exact certificates for U3: lower p=0.524232 s=0.808034 (min slack 2.46e-6), upper p=0.524615 s=0.807745
  (min slack 3.75e-6). Both pass tools/xcheck.py (rows rebuilt with #1058's verify.py primitives). Files
  results/cert_U3_lower.json, results/cert_U3_upper.json. So 0.524232 < p_c < 0.524615 (width 0.000383, #1058: 0.000600).
- L3 (74k columns) stalled for over 3 h: IPX leaves its interior phase after 5 iterations and refactors the basis
  preconditioner without end. HiPO and the primal form did not finish in 560 s either (set A: primal IPX 59 s, same margin).
  L3 run stopped at 21:07.
- U6 = set A + trees 14, 12, 6, 1, 0, 13 (201,484 columns): lower crossing 0.5242387 (2.9 h). Upper grid running.
- 21:57: exact certificate for U6 lower (p=0.524238, s=0.808029) started.
- The user extended the PC-842 work to the end of 19 December (Astana time), same limits: up to 192 cores, nothing posted without approval.

## 5. Solver work (2026-12-16 evening, Astana time)
- Sparse normalization (slack >= 1e-8 everywhere, margin tau only on the two singleton columns, so no dense column):
  set A fine (84-99 s), L3 still times out (IPX and HiPO, 18 min). Box |y| <= 1e4 (or 1e3): L3 still times out.
  Set A with the box has max |y| about 6,000 (the multipliers are far from unique).
- Stalls are erratic: set A + tree 7 alone stalls at p=0.52423 (solved at 0.52424 before), A + tree 9 solves (384 s),
  every pair of symmetric trees tested stalls within 15 min.
- PDLP (HiGHS first-order, 25 min limit, not converged) still returns useful multipliers. True minimum slack
  (computed from the matrix): set A p=0.52419: 2.37e-4 (optimum 2.39e-4). L3 p=0.52423: +4.74e-5 (tol 1e-9).
- No GPU on this machine (CPU PDLP only).
- 23:03: stopped the IPX grids for L6 (4.8 h) and all6 (5 h). Started PDLP searches (1 h each):
  L6 lower, U6 upper, all6 lower and upper. src/pdlp.py saves multipliers with positive true slack,
  src/certify.py takes them with YFILE=... for the exact check.
- Clarabel 0.11.1 (direct LDL interior point): set A margin 2.39244e-4 (optimum), max |y| 2.3, but 1,523 s.
  L3 not finished in 1,600 s. Dual simplex and IPX without presolve: nowhere after 1,500 s.
- 23:14: PDLP insurance for U6 lower (p = 0.524234, 0.524236, 0.524238), IPX certificate still running.
- Planarity filter (src/planar.py): states whose non-ghost blocks cross in the cyclic port order around the patch
  have vanishing weight on large tori (a crossing needs a wrapping cluster without ghost bonds), so their constraints
  could be dropped. Consistency: 280,060 transitions from allowed parents, none to disallowed children.
  Result: no gain. T1058 0.52419820 / 0.52477633 both ways. A 0.52422653 / 0.52464577 both ways
  (columns 7,336 -> 6,834 and 31,462 -> 28,810). Not used.
- Soft-min L-BFGS ascent (src/smooth.py, my own): set A p=0.52419 reached 2.06e-4 after 686 s, L3 p=0.52423 +2.2e-5.

## 6. Night of 16-17 December (Astana time)
- PDLP after 1 h (00:05): poor on larger sets. L6 lower p=0.524240 +2.2e-6 (only success). U6 lower even at
  0.524234 negative (IPX threshold 0.5242387). all6 negative everywhere tried.
- Soft-min ascent after 20 min: A p=0.52419 2.33e-4 (optimum 2.39e-4), L3 p=0.52423 +5.08e-5. Clarabel faer: MaxTime.
- PARDISO (pypardiso 0.4.7, MKL, 32 threads) factorizes the normal matrix A^T W A: L3 (40,218) 25 s, all6 (175,370)
  321 s. A custom interior-point method would be robust but about 5 h per all6 LP. Kept as fallback.
- Greedy scores (section 3 runs) show the symmetric 6-site trees (3, 7, 9, 11, 15) help the lower bound most, and the
  asymmetric ones (14, 12, 6, 1, 13, 0) help the upper bound most. IPX stalls on sets with symmetric trees.
- 00:25: 16 soft-min runs of 3 h, warm start from the U3 certificates (rows match exactly), beta 1e5 to 1e7:
  all6 and LS (= U3 + trees 7, 9, 11, 15, 3, 188,118 columns) lower at p = 0.524240, 0.524245, 0.524250, 0.524255,
  all6 and U6 upper at p = 0.524600, 0.524595, 0.524590, 0.524585.
- Own interior-point method (src/ipm.py, Mehrotra predictor-corrector, PARDISO normal equations, ordering once).
  First version (regularization 1e-12 x max diagonal) plateaued: A 2.356e-4, L3 p=0.52423 4.30e-5 (70 it, 19 min,
  where IPX always stalls). Fixed regularization 1e-9: A reaches 2.3805e-4 by iteration 50 (gap 2.6e-7).
- 01:04: IPM (delta 1e-9) on LS lower p = 0.524240, 0.524245, 0.524250 (24 threads each, warm from U3 cert), and
  all6 lower p=0.524245, all6 upper p=0.524600 (40 threads each, about 6 min per iteration expected).

## 6b. Night of 16-17 December (Astana time)
- U6 lower exact certificate (IPX, 2.6 h): CERTIFIED lower p=0.524238 s=0.808029, minimum slack 4.27e-7, and
  tools/xcheck.py OK (64,771 nonzero multipliers). File results/cert_U6_lower.json. The U6 upper IPX grid is no longer running
  (no output), so U6 upper is covered by the soft-min runs.
- 02:28: IPM on LS lower (79 iterations, about 80 min each, 24 threads): true minimum slack p=0.524240 +2.236e-5,
  p=0.524245 +1.890e-6, p=0.524250 -1.873e-5. Exact check (certify.py with YFILE): CERTIFIED lower p=0.524245 s=0.808024,
  minimum slack 1.8904e-6 (results/cert_LS_lower.json), and p=0.524240 (results/cert_LS_lower_0.524240.json).
- Soft-min after stage 2 (beta=1e6, 1.8 h): all6 lower p=0.524240 +2.09e-5, 0.524245 +7.02e-6, 0.524250 -6.98e-6.
  all6 upper p=0.524600 +1.17e-5, 0.524595 -1.7e-7, 0.524590 -1.40e-5. LS lower 0.524240 +1.34e-5 (the IPM is better).
  U6 upper all negative (0.524600 -2.26e-5).
- all6 IPM: about 500 s per iteration at 40 threads (factorization), iteration 10 after 83 min.
- Stopped my four old waiting shells (greedy, 3-shape crossings, primal and HiPO test, Clarabel test). Their programs had ended.
- 7-site shapes: 48 (46 trees with 9 ports, 117k to 352k states each, and 2 hexagon-plus-pendant shapes with 7 ports).
  A 7-site tree is 6 to 12 times larger than a 6-site tree. Not pursued: each LP with them would take 10+ hours.
- 02:32: two more all6 IPM runs, lower p=0.524248 and upper p=0.524593 (40 threads each), aimed at the expected crossings.
- 02:34: #1058 is gone from GitHub: the issue, the account renasagiri and the repository all return 404 (REST and GraphQL),
  while the issue timeline still lists the acceptance on 2026-12-15 13:36 UTC. The website (commons_contributions.json)
  still lists #1058 with grade A, materials at the GitHub commit 1362295a. The Hugging Face mirror has only i221 and i528.
  The #1058 repository has no license file. Decision: the release gets its own full proof write-up (method credited to
  Ren Asagiri, #1058) and contains none of their code. The local clone ref/r1058 stays as the cross-check reference.
- 02:38: release verifier release/pc842-kagome-larger-patches/verify.py (standard library only). It rebuilds states and
  first-deletion rows from the template list, computes every transition twice (label rule and union-find on ports,
  stops on any difference) and runs the exact slack test. Matches certify.py: A lower 6.823376e-6, LS lower 1.890405e-6
  (18 s), U3 upper 3.749753e-6 (10 s).
- 02:47: checked the martini criterion source (Bollobás and Riordan, arXiv:1001.4674, Corollary 2.3 and Figure 2.5):
  a labelled 3-uniform plane hyperlattice isomorphic to its dual percolates if P(all) > P(none) and has exponential
  decay if P(all) < P(none), with no symmetry condition on the hyperedge law. This is the input #1058 used.
- release/pc842-kagome-larger-patches/proof.md: full restatement of the #1058 argument (ports, interpolation, ghost
  field, derivative identity, consistency rows with the O(P) lemma, certificate, limits), placeholders for final values.
- 03:24: soft-min finished (3 h, stages up to beta=1e7). all6 lower p=0.524240 +2.420e-5, 0.524245 +1.034e-5,
  0.524250 -3.71e-6, 0.524255 -1.58e-5. all6 upper p=0.524585 -2.43e-5, 0.524590 -1.04e-5, 0.524595 +3.457e-6,
  0.524600 +1.529e-5. LS lower 0.524240 +1.63e-5 (IPM: 2.24e-5), 0.524245 -4.6e-6 (IPM: +1.89e-6). U6 upper all negative
  (0.524600 -1.93e-5). Exact checks started for all6 upper p=0.524595 s=0.807760 and all6 lower p=0.524245 s=0.808024.
- 03:27: soft-min round 2 (2 h, beta 1e7, 3e7, 1e8), warm from the saved all6 multipliers: lower p = 0.524247, 0.524248,
  0.524249 and upper p = 0.524594, 0.524593, 0.524592. Output results/smooth2/ (y saved to results/smooth/ if positive).
- 03:27: CERTIFIED all6 upper p=0.524595 s=0.807760, minimum slack 3.4568e-6 (results/cert_all6_upper.json, 175,370
  nonzero multipliers from soft-min). verify.py VERIFIED (34 s, 16 processes). Also all6 lower p=0.524245 (slack 1.03e-5),
  the same p as LS. Certified interval now 0.524245 < p_c < 0.524595 (width 0.000350).
- 03:35: stopped the IPM runs at all6 lower 0.524245 and upper 0.524600 (iteration 17 of about 70, superseded by the
  soft-min certificates at 0.524245 and 0.524595, and the old code saved nothing before the end). src/ipm.py now saves the
  best positive iterate whenever it improves. New IPM runs (new code, MAXIT=80, timeout 60,000 s): all6 lower 0.524250 and
  upper 0.524592, the soft-min crossings shifted by the soft-min shortfall measured on LS (about 6e-6). The runs at lower
  0.524248 and upper 0.524593 (old code, started 02:32) continue.
- 03:50: release drafts generated from the current certificates by tools/finalize.py (README.md, proof.md,
  check_output.txt, certificates/, results/checks/, src/), and the issue draft (release/issue.md, outside the repository
  folder). The cross-check script tools/xcheck.py stays out of the release, because it follows #1058's code closely and
  that code had no license. The papers of Wierman, Yu and Huang and of Scullard and Jacobsen were not opened, so the texts
  cite them only as quoted on the problem page and in #1058.
- [a log entry from the side discussion about #1058 was left out here]
- 05:26: soft-min round 2 finished (2 h, beta 1e7, 3e7, 1e8). all6 lower p=0.524247 +6.097e-6, 0.524248 +2.788e-6,
  0.524249 -5.23e-7. all6 upper p=0.524594 +7.40e-7, 0.524593 -2.36e-6, 0.524592 -5.48e-6. The later stages gained
  little (lower 0.524249: -9.4e-7, -6.2e-7, -5.2e-7 after the three stages).
- 05:28: CERTIFIED all6 lower p=0.524248 s=0.808022 (minimum slack 2.788e-6, 175,356 nonzero multipliers) and all6 upper
  p=0.524594 s=0.807761 (minimum slack 7.398e-7, 175,370 nonzero multipliers). Both XCHECK OK, and verify.py VERIFIED
  both (28 s and 29 s, 8 processes). Certified interval now 0.524248 < p_c < 0.524594 (width 0.000346).
- 05:30: stopped the IPM run at all6 lower 0.524248 (old code, iteration 20), which the soft-min certificate made
  redundant. New IPM run (new code, MAXIT=80, timeout 60,000 s) at all6 lower 0.524249, the fallback if 0.524250 fails.
  Still running: lower 0.524250 and upper 0.524592 (new code, from 03:35) and upper 0.524593 (old code, from 02:32).
- 10:23: the IPM run at all6 lower 0.524250 turned positive at iteration 54 (true minimum slack +1.504e-6) and saved
  its iterate (copied to results/ipm_snap/all6_lower_0.524250_it54.npy). CERTIFIED lower p=0.524250 s=0.808020 (minimum
  slack 1.504e-6, 175,370 nonzero multipliers), XCHECK OK, verify.py VERIFIED (36 s). Certified interval now
  0.524250 < p_c < 0.524594 (width 0.000344). The run continues to its end (MAXIT=80) for a larger margin.
- 10:25: stopped the IPM run at all6 lower 0.524249 (iteration 39), the fallback for 0.524250, now not needed.
- 11:25: the IPM run at all6 upper 0.524593 (old code, MAXIT=70) ended with true minimum slack +2.249e-6 (gap 7.1e-6,
  not fully converged). CERTIFIED upper p=0.524593 s=0.807762 (minimum slack 2.249e-6, 175,370 nonzero multipliers),
  XCHECK OK, verify.py VERIFIED (20 s). Certified interval now 0.524250 < p_c < 0.524593 (width 0.000343). The lower
  0.524250 run was at +6.53e-6 at iteration 64 and still rising. So the interior-point values lie well above the
  soft-min ones: by 1.02e-5 so far at lower 0.524250 (soft-min -3.71e-6), and by 4.6e-6 at upper 0.524593 (soft-min
  -2.36e-6) at the end of a run that had not fully converged.
- 11:28: tested the lower 0.524250 iterate (iteration 65) unchanged at p=0.524251 (s=0.808020) and p=0.524252
  (s=0.808019) with certify.py: minimum slack -1.64e-4 and -5.59e-4. Fixed multipliers do not carry over to the next p,
  so no further lower run is started.
- 12:09: the IPM run at all6 upper 0.524592 turned positive at iteration 70 (true minimum slack +1.92e-8) and saved its
  iterate (copied to results/ipm_snap/all6_upper_0.524592_it70.npy). That iterate passes certify.py (upper p=0.524592
  s=0.807763, exact minimum slack 1.9242e-8), xcheck.py and verify.py (23 s). Certified interval now
  0.524250 < p_c < 0.524592 (width 0.000342). Both remaining runs continue to their end (MAXIT=80).
- 12:59: both remaining IPM runs ended after 80 iterations: all6 lower 0.524250 with true minimum slack +7.947e-6 and
  all6 upper 0.524592 with +1.483e-6. Final certificates from the end of these runs: CERTIFIED lower p=0.524250
  s=0.808020 (minimum slack 7.947e-6) and upper p=0.524592 s=0.807763 (minimum slack 1.483e-6), both XCHECK OK and
  verify.py VERIFIED (19 s each). Final certified interval 0.524250 < p_c < 0.524592 (width 0.000342, against 0.000600
  for #1058). The earlier certificate from iteration 54 of the lower run is kept in results/ipm_snap/.
