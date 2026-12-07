#!/usr/bin/env python3
"""FALLSCRIPT-on-Ontos experiment runner.

Compares, over the same corpus and the same evidence losses:

  A (baseline)  — plain provenance/dependency reconstruction. The reader
                  gets the claim decomposed into components, each tagged
                  with its load-bearing evidence (this is what Ontos
                  provenance gives you, made explicit). After a loss the
                  reader drops every component whose evidence is gone,
                  invalidated, or contradicted, and serves the remainder
                  IF every remaining component is independently
                  meaningful (standalone). This is a *generous* model of
                  reconstruction: systematic, no mistakes.
  B (FALLSCRIPT)— the precomputed fallback authored at certification
                  time, served by ontos.degrade.degrade().

Scoring (pre-registered in docs/fallscript-ontos-test.md):
  - A served conclusion is CORRECT iff every evidence id it relies on is
    intact in that cell (independent validator below, shared by A and B).
  - Value: each claim is worth 3.0 in total. B's full conclusion = 3.0,
    a certified-fallback = 2.0, a proposal-only fallback = 1.0.
    A's remainder = the sum of its surviving component weights.
  - Unsupported = served but not correct. (By construction both
    algorithms only serve conclusions whose relied-on evidence is
    intact, so this is a check on the implementations, not a free pass:
    the validator is independent of both serving paths.)
  - Reconstruction effort is a PROXY, labelled as such: the number of
    discrete steps each path's own algorithm performs per cell
    (components inspected + keep/drop decisions + validity checks for
    A; fallback lookup + fallback-evidence checks for B). It is not a
    human timing measurement.
  - Contradiction preservation: in CONTRADICTORY cells, does the served
    output (or, if nothing is served, the result) make the conflict
    visible?

Cells: for each claim, each of its evidence ids is lost, once per loss
kind (missing / invalidated / contradictory). No-loss cells are a
sanity control and are reported separately.

Run:  python3 scripts/fallscript_experiment.py [--out results.json]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ontos.degrade import EvidenceLoss, LossKind, build_sample_claims, degrade

FULL_VALUE = 3.0
FALLBACK_VALUE = 2.0
PROPOSAL_ONLY_VALUE = 1.0

# Component decomposition of each claim for representation A.
# (evidence_id, fragment, weight, standalone)
# Weights sum to FULL_VALUE per claim. `standalone` records whether the
# fragment is an independently meaningful statement on its own — a
# fragment that only interprets another fragment (severity-meaning's
# definition) is not.
COMPONENTS: dict[str, list[tuple[str, str, float, bool]]] = {
    "recurrence-by-title": [
        ("finding.title", "findings share the same title", 1.0, True),
        ("finding.in_run", "the findings appear in more than one run", 2.0, True),
    ],
    "severity-qualified-recurrence": [
        ("finding.title", "findings share the same title", 1.0, True),
        ("finding.severity", "the findings share the same severity", 1.0, True),
        ("finding.in_run", "the findings appear in more than one run", 1.0, True),
    ],
    "org-rollup-recurrence": [
        ("finding.title", "findings share the same title", 1.0, True),
        ("finding.in_run", "the findings appear in more than one run", 1.0, True),
        ("run.in_exercise", "the runs belong to exercises", 0.5, True),
        ("exercise.in_organization", "the exercises belong to organizations", 0.5, True),
    ],
    "exercise-rollup-recurrence": [
        ("finding.title", "findings share the same title", 1.0, True),
        ("finding.in_run", "the findings appear in more than one run", 1.0, True),
        ("run.in_exercise", "the runs belong to exercises", 1.0, True),
    ],
    "timeline-order": [
        ("event.occurred_at", "events carry timestamps, so they can be ordered", 2.0, True),
        ("event.in_run", "events were recorded for a run", 1.0, True),
    ],
    "severity-in-run": [
        ("finding.severity", "findings carry severity values", 2.0, True),
        ("finding.in_run", "findings were recorded in a run", 1.0, True),
    ],
    "organization-of-exercise": [
        ("exercise.in_organization", "each exercise belongs to the organization that runs it", 3.0, True),
    ],
    "severity-meaning": [
        ("finding.severity", "a severity value 'critical' was recorded", 1.0, True),
        ("finding.severity.definition", "'critical' is the highest urgency level", 2.0, False),
    ],
}


def reconstruct_a(claim, losses):
    """Representation A. Returns (served_text, relied_ids, value, steps,
    contradiction_visible)."""
    steps = 0
    lost = {l.id: l for l in losses}
    comps = COMPONENTS[claim.id]
    kept = []
    for ev_id, fragment, weight, standalone in comps:
        steps += 1  # inspect this component's evidence status
        if ev_id in lost:
            steps += 1  # decide to drop it
        else:
            kept.append((ev_id, fragment, weight, standalone))
    if not kept:
        return None, set(), 0.0, steps, any(
            l.kind is LossKind.CONTRADICTORY for l in losses if l.id in {c[0] for c in comps}
        )
    if len(kept) == len(comps):
        # No loss touched this claim: the full conclusion stands as-is
        # (the standalone rule governs *remainders*, not the original).
        return claim.text, {c[0] for c in comps}, FULL_VALUE, steps, False
    steps += 1  # decide whether the remainder is still a valid conclusion
    if not all(s for *_x, s in kept):
        return None, set(), 0.0, steps, False
    text = "; ".join(f for _i, f, _w, _s in kept)
    value = sum(w for _i, _f, w, _s in kept)
    if {i for i, *_ in kept} == {c[0] for c in comps}:
        text, value = claim.text, FULL_VALUE
    # A's served text has no channel for surfacing a contradiction.
    return text, {i for i, *_ in kept}, value, steps, False


def serve_b(claim, losses):
    """Representation B. Returns (result, relied_ids, value, steps)."""
    steps = 1  # look up the claim's precomputed degradation entry
    result = degrade(claim, losses)
    if result.status == "served_full":
        return result, {ev.id for ev in claim.evidence}, FULL_VALUE, steps
    if result.status == "served_fallback" and claim.fallback is not None:
        steps += len(claim.fallback.evidence)  # verify fallback evidence intact
        value = PROPOSAL_ONLY_VALUE if result.label == "proposal-only" else FALLBACK_VALUE
        return result, {ev.id for ev in claim.fallback.evidence}, value, steps
    return result, set(), 0.0, steps


def is_correct(relied_ids: set, losses) -> bool:
    """Independent validator: a served conclusion is correct iff none of
    the evidence it relies on was lost (any kind)."""
    return not (relied_ids & {l.id for l in losses})


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None, help="write full results JSON here")
    args = ap.parse_args()

    claims = build_sample_claims()
    rows = []
    for claim in claims:
        for ev in claim.evidence:
            for kind in LossKind:
                losses = [
                    EvidenceLoss(
                        id=ev.id,
                        kind=kind,
                        detail=f"experiment cell: {kind.value} loss of {ev.id}",
                        conflicting_text=f"a second certified definition conflicts on {ev.id}"
                        if kind is LossKind.CONTRADICTORY
                        else None,
                    )
                ]
                a_text, a_rel, a_val, a_steps, a_contra = reconstruct_a(claim, losses)
                b_res, b_rel, b_val, b_steps = serve_b(claim, losses)
                rows.append(
                    {
                        "claim": claim.id,
                        "lost_evidence": ev.id,
                        "loss_kind": kind.value,
                        "a_served": a_text is not None,
                        "a_value": a_val if a_text else 0.0,
                        "a_correct": is_correct(a_rel, losses) if a_text else None,
                        "a_steps": a_steps,
                        "a_contradiction_visible": a_contra if a_text else False,
                        "b_served": b_res.served_text is not None,
                        "b_status": b_res.status,
                        "b_value": b_val if b_res.served_text else 0.0,
                        "b_correct": is_correct(b_rel, losses) if b_res.served_text else None,
                        "b_steps": b_steps,
                        "b_contradiction_visible": b_res.contradiction_visible,
                    }
                )

    def agg(rs):
        return {
            "cells": len(rs),
            "a_value": round(sum(r["a_value"] for r in rs), 2),
            "b_value": round(sum(r["b_value"] for r in rs), 2),
            "a_served": sum(r["a_served"] for r in rs),
            "b_served": sum(r["b_served"] for r in rs),
            "a_unsupported": sum(1 for r in rs if r["a_served"] and not r["a_correct"]),
            "b_unsupported": sum(1 for r in rs if r["b_served"] and not r["b_correct"]),
            "a_steps": sum(r["a_steps"] for r in rs),
            "b_steps": sum(r["b_steps"] for r in rs),
        }

    summary = {"all": agg(rows)}
    for kind in LossKind:
        summary[kind.value] = agg([r for r in rows if r["loss_kind"] == kind.value])
    contra = [r for r in rows if r["loss_kind"] == "contradictory"]
    summary["contradiction_preservation"] = {
        "cells": len(contra),
        "a_visible_when_served": sum(
            1 for r in contra if r["a_served"] and r["a_contradiction_visible"]
        ),
        "b_visible": sum(1 for r in contra if r["b_contradiction_visible"]),
    }
    # Sanity control: no loss -> both serve the full conclusion.
    control_ok = all(
        degrade(c, []).status == "served_full" and reconstruct_a(c, [])[2] == FULL_VALUE
        for c in claims
    )
    summary["no_loss_control_ok"] = control_ok

    print(json.dumps(summary, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
