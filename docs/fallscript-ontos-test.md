# FALLSCRIPT on Ontos: the kill-criterion test

**Date:** 2026-12-07 · **Branch:** `fallscript-test` · **Verdict: LOSE**

Question (bounded, pre-registered before the run): do *precomputed
fallback conclusions*, authored at certification time, beat
*reconstruction from a plain provenance/dependency graph* after evidence
loss, on Ontos's own certified terms?

Win condition, fixed in advance: representation B (precomputed
fallbacks) serves **measurably more correct conclusions** than
representation A (reconstruction), with **zero more unsupported**
conclusions. If A reconstructs as well, FALLSCRIPT has not established a
distinct capability on Ontos and the report says so. That is what
happened.

## Method

- **Corpus:** 8 conclusions over the slice-1 sample dataset, built from
  terms `ontos generate` actually produces (`finding.title`,
  `finding.severity`, `finding.in_run`, `run.in_exercise`,
  `exercise.in_organization`, `event.occurred_at`, `event.in_run`).
  A test asserts every referenced term exists in a generated store, so
  the corpus cannot silently drift onto invented terms.
- **Cells:** for each claim, each load-bearing evidence item is lost
  once per loss kind: 19 evidence points × 3 kinds = **57 cells**, plus a
  no-loss control (both representations serve the full conclusion;
  control passed).
- **Loss kinds are kept strictly separate** in the code
  (`ontos.degrade.LossKind`), the data, and this report — the
  epistemic-laundering guard. *Missing* (evidence gone), *invalidated*
  (evidence rested on a wrong premise), and *contradictory* (a second
  certified definition conflicts; the conflict must remain visible) are
  never collapsed.
- **Representation A** is deliberately *generous*: a systematic reader
  with the claim decomposed into evidence-tagged components drops every
  component whose evidence is lost and serves the remainder if every
  remaining component is independently meaningful. No mistakes, no
  fatigue. This is a stronger baseline than an unaided human reader.
- **Representation B** is `ontos.degrade.degrade()`: the fallback
  authored at certification time, needing a strict subset of the
  evidence, served only if that subset is intact. A fallback not
  authored to partition around a contradiction is blocked by one.
  Proposal-only fallbacks are labelled as such and never as certified.
  The original certified conclusion is always preserved as the archival
  record, distinct from what is currently endorsed.
- **Scoring:** a served conclusion is *correct* iff every evidence item
  it relies on is intact in that cell (an independent validator, shared
  by both paths). Value: full conclusion 3.0; certified-fallback 2.0;
  proposal-only fallback 1.0; A's remainder = sum of surviving
  component weights (components sum to 3.0 per claim).
  *Reconstruction effort* is a **proxy**, not a human timing: the number
  of discrete steps each path's own algorithm performs per cell
  (inspections + keep/drop decisions + validity checks for A; lookup +
  fallback-evidence checks for B).

## Results

| Loss kind | Cells | A value | B value | A served | B served | A unsupported | B unsupported | A steps (proxy) | B steps (proxy) |
|---|---|---|---|---|---|---|---|---|---|
| missing | 19 | 31.0 | 16.0 | 17 | 9 | 0 | 0 | 88 | 30 |
| invalidated | 19 | 31.0 | 16.0 | 17 | 9 | 0 | 0 | 88 | 30 |
| contradictory | 19 | 31.0 | 2.0 | 17 | 2 | 0 | 0 | 88 | 19 |
| **all** | **57** | **93.0** | **34.0** | **51** | **20** | **0** | **0** | **264** | **79** |

Contradiction preservation (contradictory cells only): B's result
carries the conflict visibly in **19/19** cells; A's served text made it
visible in **0/17** served cells — reconstruction silently drops the
contested component and says nothing about the conflict.

Reproduce: `python3 scripts/fallscript_experiment.py`

## Verdict: LOSE

B served fewer correct conclusions than A in every loss kind — 34.0
points of value against 93.0, 20 cells served against 51 — while the
unsupported count tied at zero. Under the pre-registered win condition,
**precomputed fallbacks do not establish a distinct capability on
Ontos**: a systematic reconstruction from the dependency graph recovers
more useful, correct conclusions than the fallbacks authored here.

Two findings survive the loss, and they are narrower than FALLSCRIPT's
claim:

1. **Effort.** B's lookup cost ~3.3× fewer steps than A's reconstruction
   (79 vs 264, proxy metric). Precomputation buys speed of answer, not
   correctness of answer — on this corpus.
2. **Contradiction visibility.** B never hides a contradiction; A's
   remainder silently omits one in every served contradictory cell.
   That is an architectural property of carrying loss status in the
   result type, and it does not require precomputed fallbacks to get —
   a reconstruction path that surfaces loss status would have it too.

Why B lost, mechanically: the authored fallbacks share load-bearing
evidence with the full claims (nearly every fallback still needs
`finding.in_run`), so a single loss blocks the fallback as often as it
blocks the claim; and fallbacks not authored as contradiction
partitions are (correctly) blocked by contradictory evidence, which is
why B serves only 2/19 contradictory cells. More independent fallbacks
would raise B's score — and would also raise its authoring cost, which
is the trade the construct has to beat, not assume away.

## Limitations

- The corpus is small (8 claims, sample dataset) and the components and
  weights for A are the experimenter's decomposition; a different
  weighting changes magnitudes, though A would have to lose ~2/3 of its
  value before the verdict flipped.
- A's reader is an algorithm, not a human: real human reconstruction
  would be slower and error-prone, which would move the *effort* result
  further in B's favour and might move correctness too. That is a
  different (human-subjects) experiment; this one does not claim it.
- Effort is an algorithmic step count proxy, labelled as such, not a
  measured human reconstruction time.
- Missing and invalidated produced identical scores because both
  serving paths treat them identically (evidence unusable either way);
  they differ in what an operator should *do* next, which this test
  does not score. They are still reported separately, by design.

## TDD evidence (INV-060–062)

- Red (before `src/ontos/degrade.py` existed):
  `pytest tests/test_degrade.py` →
  `ModuleNotFoundError: No module named 'ontos.degrade'` (collection
  error, 2026-12-07).
- Green: `tests/test_degrade.py` 11 passed; the experiment-runner tests
  execute the harness end to end and assert its control cell and the
  zero-unsupported invariant (INV-062). Full suite result is recorded in
  the pull request / merge record for this branch.
