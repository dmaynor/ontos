"""Contradiction detection between certified terms.

What "conflict" means in Ontos - the narrowest definition the store's
schema can actually support, stated precisely:

Two DISTINCT certified terms conflict when all of these hold:

1. they have the same ``kind``;
2. they claim the same source binding - the same ``source_table`` and
   ``source_column``; and
3. their certified content is incompatible: the definition text differs,
   or (for relationships) the ``related_term`` target differs.

Why the exclusions matter as much as the rule:

- Different kinds are complementary, not competing. ``generate`` emits
  both an attribute (``finding.run_id``) and a relationship
  (``finding.in_run``) for one foreign-key column; they describe the
  same column in different roles and must never read as a conflict.
- Terms with no source binding (``source_table`` is None) make no
  source claim, so there is nothing mechanical to contradict.
- Vocabulary *value* terms - kind ``entity`` carrying a
  ``source_column``, e.g. ``verdict.held`` / ``verdict.falsified`` -
  are excluded: each defines a distinct enumerated *value* of a column,
  not the concept the column represents, and the store does not record
  which value a term defines, so two value terms cannot be told apart
  from two competing concept definitions by any mechanical rule.
  Entity terms generated from schema always have ``source_column``
  None, so this exclusion costs the rule nothing on generated terms.
- Identical definition and identical target under the same binding is
  a duplicate statement of the same meaning, not an incompatibility.

Detection is deterministic and purely a function of the terms in the
store. No model is consulted. Persistence, recording, and resolution
live in :mod:`ontos.store`; this module only decides.

This module deliberately does NOT reuse ``ontos.degrade``: that is the
FALLSCRIPT experiment's in-memory representation (authored fallbacks
over hypothetical evidence losses, no store, no certification state).
Contradiction visibility in serving needed the store's actual certified
terms, persistent records, and human resolution, so it is implemented
against the store directly; degrade.py stays experimental and off the
serving path.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # store imports this module; no runtime cycle
    from ontos.store import Term


def binding_key(term: Term) -> tuple[str, str | None] | None:
    """The source binding a term claims, or None if it claims none.

    Vocabulary value terms (entity kind with a source column) return
    None here: see the module docstring for why they are out of scope
    for mechanical conflict detection.
    """
    if term.source_table is None:
        return None
    if term.kind == "entity" and term.source_column is not None:
        return None
    return (term.source_table, term.source_column)


def conflict_detail(a: Term, b: Term) -> str | None:
    """Why `a` and `b` conflict, or None if they do not.

    Both terms are assumed certified by the caller - conflict is a
    property of certified content; drafts are proposals and cannot
    contest anything yet.
    """
    if a.name == b.name or a.kind != b.kind:
        return None
    key_a, key_b = binding_key(a), binding_key(b)
    if key_a is None or key_a != key_b:
        return None
    table, column = key_a
    binding = f"{table}.{column}" if column else table
    if a.related_term != b.related_term:
        return (
            f"certified {a.kind} terms '{a.name}' and '{b.name}' claim the "
            f"same source binding ({binding}) but point at different "
            f"targets ('{a.related_term}' vs '{b.related_term}')"
        )
    if a.definition != b.definition:
        return (
            f"certified {a.kind} terms '{a.name}' and '{b.name}' claim the "
            f"same source binding ({binding}) but carry different "
            f"certified definitions"
        )
    return None


def conflict_category(a: Term, b: Term) -> str | None:
    """The machine-readable category of a conflict, for later
    evaluation/clustering of contradiction history: which part of the
    certified content is incompatible. None if the terms do not
    conflict."""
    if conflict_detail(a, b) is None:
        return None
    if a.related_term != b.related_term:
        return "target-mismatch"
    return "definition-mismatch"


def find_conflicts(terms: list[Term]) -> list[tuple[Term, Term, str]]:
    """All conflicting pairs among `terms` (certified terms only are
    considered), as (term_a, term_b, detail) with term_a.name < term_b.name."""
    certified = sorted(
        (t for t in terms if t.state == "certified"), key=lambda t: t.name
    )
    pairs: list[tuple[Term, Term, str]] = []
    for i, a in enumerate(certified):
        for b in certified[i + 1:]:
            detail = conflict_detail(a, b)
            if detail is not None:
                pairs.append((a, b, detail))
    return pairs
