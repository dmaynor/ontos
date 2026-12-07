"""Degradation: precomputed fallback conclusions for certified terms.

FALLSCRIPT-on-Ontos experiment (see docs/fallscript-ontos-test.md).

A certified conclusion in Ontos today is binary: fully supported, or not
served. This module tests a third shape: at certification time the author
also records a *fallback* conclusion — a narrower statement that remains
defensible when part of the supporting evidence is lost — together with
the (strictly smaller) evidence set the fallback needs.

Three kinds of evidence loss are kept strictly separate, in the type
system, in the results, and in the reporting. Collapsing them is the
epistemic-laundering failure mode: "missing" must never be allowed to
disguise "contradictory".

- MISSING:       the supporting source/evidence is gone.
- INVALIDATED:   the evidence rested on a wrong premise.
- CONTRADICTORY: a second certified definition/evidence conflicts. The
                 contradiction itself must remain visible in any output;
                 it is never degraded away.

The historical record is distinct from current endorsement: every result
carries `archival_text` (the original certified conclusion, preserved)
separate from `served_text` (what may currently be asserted, if anything).

Deterministic only: no model is consulted anywhere in this module.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class LossKind(Enum):
    MISSING = "missing"
    INVALIDATED = "invalidated"
    CONTRADICTORY = "contradictory"


@dataclass(frozen=True)
class EvidenceRef:
    """One piece of load-bearing evidence: an id and the store term it
    traces to (provenance)."""

    id: str
    term: str


@dataclass(frozen=True)
class EvidenceLoss:
    id: str  # EvidenceRef.id that was lost
    kind: LossKind
    detail: str
    conflicting_text: str | None = None  # for CONTRADICTORY: the other side


@dataclass(frozen=True)
class Fallback:
    """A fallback conclusion authored at certification time.

    `evidence` must be a strict subset of the claim's evidence.
    `label` is "certified-fallback" for a conclusion a certifier endorsed
    in advance, or "proposal-only" for a statement that may be shown but
    must never be presented as certified.
    `preserves_contradiction`: the fallback was authored to *partition*
    the claim — it asserts only the uncontested part and explicitly
    carries the contradiction in its served text.
    """

    text: str
    evidence: tuple[EvidenceRef, ...]
    label: str = "certified-fallback"
    preserves_contradiction: bool = False


@dataclass(frozen=True)
class Claim:
    id: str
    text: str  # the full certified conclusion
    evidence: tuple[EvidenceRef, ...]
    fallback: Fallback | None = None


@dataclass(frozen=True)
class DegradedResult:
    claim_id: str
    status: str  # served_full | served_fallback | retracted | contested
    served_text: str | None
    label: str  # certified | certified-fallback | proposal-only | none
    archival_text: str  # the original conclusion, always preserved
    loss_status: str  # none | missing | invalidated | contradictory
    reason: str
    contradiction_visible: bool


def degrade(claim: Claim, losses: list[EvidenceLoss]) -> DegradedResult:
    """Apply evidence losses to a claim and return what may be served.

    Pure and deterministic: the same claim and losses always produce the
    same result.
    """
    full_ids = {ev.id for ev in claim.evidence}
    affecting = [l for l in losses if l.id in full_ids]
    contradictions = [l for l in affecting if l.kind is LossKind.CONTRADICTORY]
    contradiction_visible = bool(contradictions)

    if not affecting:
        return DegradedResult(
            claim_id=claim.id,
            status="served_full",
            served_text=claim.text,
            label="certified",
            archival_text=claim.text,
            loss_status="none",
            reason="all load-bearing evidence intact",
            contradiction_visible=False,
        )

    # If several losses affect the claim, a contradiction dominates the
    # reported status: it is the one a reader must not miss.
    if contradictions:
        loss_status = LossKind.CONTRADICTORY.value
    else:
        loss_status = affecting[0].kind.value
    reason = "; ".join(
        f"{l.kind.value}: {l.id} ({l.detail})" for l in affecting
    )

    fb = claim.fallback
    if fb is not None:
        fb_ids = {ev.id for ev in fb.evidence}
        # A loss blocks the fallback if the fallback itself needs that
        # evidence. A contradiction on evidence the fallback does NOT
        # need blocks it only if the fallback was not authored to
        # partition around contradictions.
        blocked = [
            l
            for l in losses
            if l.id in fb_ids
            or (l.kind is LossKind.CONTRADICTORY and not fb.preserves_contradiction and l.id in full_ids)
        ]
        if not blocked:
            served = fb.text
            if contradictions:
                notes = "; ".join(
                    f"contested evidence {l.id}: {l.conflicting_text or l.detail}"
                    for l in contradictions
                )
                served = f"{served} [{notes}]"
            return DegradedResult(
                claim_id=claim.id,
                status="served_fallback",
                served_text=served,
                label=fb.label,
                archival_text=claim.text,
                loss_status=loss_status,
                reason=reason,
                contradiction_visible=contradiction_visible,
            )

    return DegradedResult(
        claim_id=claim.id,
        status="contested" if contradiction_visible else "retracted",
        served_text=None,
        label="none",
        archival_text=claim.text,
        loss_status=loss_status,
        reason=reason,
        contradiction_visible=contradiction_visible,
    )


# ---------------------------------------------------------------------------
# The experiment corpus: conclusions over the slice-1 sample dataset.
#
# Every EvidenceRef.term names a term that `ontos generate` actually
# produces from the bundled sample database (asserted in
# tests/test_degrade.py). Fallbacks are the precomputed conclusions a
# certifier would author alongside the full conclusion.
# ---------------------------------------------------------------------------

def _ev(id: str, term: str | None = None) -> EvidenceRef:
    return EvidenceRef(id=id, term=term or id)


def build_sample_claims() -> list[Claim]:
    title = _ev("finding.title")
    severity = _ev("finding.severity")
    sev_def = _ev("finding.severity.definition", term="finding.severity")
    fin_run = _ev("finding.in_run")
    run_ex = _ev("run.in_exercise")
    ex_org = _ev("exercise.in_organization")
    ev_time = _ev("event.occurred_at")
    ev_run = _ev("event.in_run")

    return [
        Claim(
            id="recurrence-by-title",
            text="Findings with the same title recurred across multiple runs.",
            evidence=(title, fin_run),
            fallback=Fallback(
                text="Findings were recorded in more than one run; which findings they were is unresolved.",
                evidence=(fin_run,),
            ),
        ),
        Claim(
            id="severity-qualified-recurrence",
            text="Findings with the same title and the same severity recurred across multiple runs.",
            evidence=(title, severity, fin_run),
            fallback=Fallback(
                text="Findings with the same title recurred across multiple runs; their severity qualification is unresolved.",
                evidence=(title, fin_run),
            ),
        ),
        Claim(
            id="org-rollup-recurrence",
            text="Findings with the same title recurred across multiple organizations.",
            evidence=(title, fin_run, run_ex, ex_org),
            fallback=Fallback(
                text="Findings with the same title recurred across multiple runs; their organization attribution is unresolved.",
                evidence=(title, fin_run),
            ),
        ),
        Claim(
            id="exercise-rollup-recurrence",
            text="Findings with the same title recurred across multiple exercises.",
            evidence=(title, fin_run, run_ex),
            fallback=Fallback(
                text="Findings with the same title recurred across multiple runs; their exercise attribution is unresolved.",
                evidence=(title, fin_run),
            ),
        ),
        Claim(
            id="timeline-order",
            text="The events of a run can be listed in chronological order.",
            evidence=(ev_time, ev_run),
            fallback=Fallback(
                text="Events were recorded for a run; their chronological order is unresolved.",
                evidence=(ev_run,),
            ),
        ),
        Claim(
            id="severity-in-run",
            text="The findings of a run can be listed with their severities.",
            evidence=(severity, fin_run),
            fallback=Fallback(
                text="Findings were recorded in a run; their severity is unresolved.",
                evidence=(fin_run,),
            ),
        ),
        Claim(
            id="organization-of-exercise",
            text="Each exercise belongs to the organization that runs it.",
            evidence=(ex_org,),
            fallback=None,  # no defensible fallback: retraction is the answer
        ),
        Claim(
            id="severity-meaning",
            text="A finding's severity 'critical' is the highest urgency level.",
            evidence=(severity, sev_def),
            fallback=Fallback(
                text="A severity value was recorded for the finding; its interpretation is unresolved.",
                evidence=(),
                label="proposal-only",
                preserves_contradiction=True,
            ),
        ),
    ]
