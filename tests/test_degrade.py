"""FALLSCRIPT-on-Ontos kill-criterion test: precomputed fallbacks (B).

These tests were written BEFORE src/ontos/degrade.py existed (INV-060).
Red run (2026-12-07, worktree fallscript-test @ 01e6d00):
    pytest tests/test_degrade.py
    -> ModuleNotFoundError: No module named 'ontos.degrade' (collection error)

The corpus is built from the slice-1 sample terms actually generated into
a store; a test below asserts every term the corpus references exists in
that store, loudly (INV-062), so the experiment cannot silently run on
invented terms.
"""

from ontos.degrade import (
    Claim,
    EvidenceLoss,
    Fallback,
    LossKind,
    build_sample_claims,
    degrade,
)
from ontos.store import Store


def _claims():
    return {c.id: c for c in build_sample_claims()}


def test_corpus_terms_exist_in_sample_store(workspace):
    with Store(workspace["store"]) as store:
        names = {t.name for t in store.list_terms()}
    missing = set()
    for claim in build_sample_claims():
        missing |= {ev.term for ev in claim.evidence if ev.term not in names}
        if claim.fallback:
            missing |= {ev.term for ev in claim.fallback.evidence if ev.term not in names}
    assert not missing, f"corpus references terms not in the sample store: {missing}"


def test_no_loss_serves_full_certified_conclusion():
    claim = _claims()["recurrence-by-title"]
    result = degrade(claim, [])
    assert result.status == "served_full"
    assert result.served_text == claim.text
    assert result.label == "certified"
    # Archival record: the original is preserved, distinct from endorsement.
    assert result.archival_text == claim.text
    assert result.loss_status == "none"


def test_missing_evidence_serves_precomputed_fallback_not_full():
    claim = _claims()["recurrence-by-title"]
    loss = EvidenceLoss("finding.title", LossKind.MISSING, "findings.title column dropped")
    result = degrade(claim, [loss])
    assert result.status == "served_fallback"
    assert result.served_text == claim.fallback.text
    assert "title" not in result.served_text.lower().split("unresolved")[0]
    assert result.archival_text == claim.text  # original preserved
    assert result.loss_status == "missing"
    assert "finding.title" in result.reason


def test_missing_evidence_with_no_fallback_retracts():
    claim = _claims()["organization-of-exercise"]
    loss = EvidenceLoss("exercise.in_organization", LossKind.MISSING, "exercises.organization_id dropped")
    result = degrade(claim, [loss])
    assert result.status == "retracted"
    assert result.served_text is None
    assert result.archival_text == claim.text


def test_invalidated_evidence_does_not_serve_full_or_a_fallback_that_needs_it():
    claim = _claims()["severity-qualified-recurrence"]
    loss = EvidenceLoss(
        "finding.severity", LossKind.INVALIDATED,
        "severity column comment described a 1-5 scale; values are text labels",
    )
    result = degrade(claim, [loss])
    assert result.status == "served_fallback"
    assert result.served_text == claim.fallback.text
    assert result.loss_status == "invalidated"


def test_contradictory_evidence_stays_visible_and_is_not_degraded_away():
    claim = _claims()["severity-meaning"]
    loss = EvidenceLoss(
        "finding.severity.definition", LossKind.CONTRADICTORY,
        "second certified definition conflicts",
        conflicting_text="'critical' is a workflow state, not an urgency level",
    )
    result = degrade(claim, [loss])
    # The contradiction itself must be in the served output.
    assert result.contradiction_visible is True
    assert result.served_text is not None
    assert "workflow state" in result.served_text
    assert result.status == "served_fallback"
    assert result.loss_status == "contradictory"


def test_contradictory_without_partition_fallback_serves_nothing_but_shows_conflict():
    claim = _claims()["organization-of-exercise"]
    loss = EvidenceLoss(
        "exercise.in_organization", LossKind.CONTRADICTORY,
        "second certified definition conflicts",
        conflicting_text="exercises belong to sponsors, not organizations",
    )
    result = degrade(claim, [loss])
    assert result.served_text is None
    assert result.contradiction_visible is True
    assert result.status == "contested"


def test_proposal_only_fallback_is_never_labelled_certified():
    claim = _claims()["severity-meaning"]
    loss = EvidenceLoss("finding.severity", LossKind.MISSING, "findings.severity dropped")
    result = degrade(claim, [loss])
    if result.served_text is not None:
        assert result.label != "certified"


def test_loss_on_unrelated_evidence_leaves_full_conclusion():
    claim = _claims()["timeline-order"]
    loss = EvidenceLoss("finding.severity", LossKind.MISSING, "unrelated")
    result = degrade(claim, [loss])
    assert result.status == "served_full"


def test_degrade_is_deterministic():
    claim = _claims()["org-rollup-recurrence"]
    loss = EvidenceLoss("exercise.in_organization", LossKind.MISSING, "gone")
    assert degrade(claim, [loss]) == degrade(claim, [loss])


def test_fallback_evidence_is_strict_subset_of_full_evidence():
    for claim in build_sample_claims():
        if claim.fallback:
            full = {ev.id for ev in claim.evidence}
            fb = {ev.id for ev in claim.fallback.evidence}
            assert fb < full, f"{claim.id}: fallback must need strictly less evidence"
