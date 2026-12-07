"""The contradiction evaluation pass: learn from recorded conflict
history without ever touching serving.

Two workstreams, both read-only and both proposal-side:

1. **Identify additional contradictions.** Conflict history (the
   structured ``evaluation`` records written by the contradiction-
   visibility build - see docs/contested-terms.md) is clustered by
   shape: source binding, source table, proposer-origin pair, and
   category. The CURRENT certified term set is then swept,
   deterministically, for pairs matching a history-motivated shape:

   - *unrecorded-conflict*: a pair that strictly conflicts under
     :mod:`ontos.conflicts`' definition but is not recorded as an open
     conflict - the shape of a store certified before recording
     existed, or of a conflict no ask ever depended on - whose binding
     or table shape appears in history;
   - *duplicate-on-collision-prone-binding*: two certified terms
     stating identical content on a binding that history shows
     recurring collisions on (>= 2 entries) - duplicates are how the
     next contradiction gets planted, because the two names diverge
     the first time one of them is edited.

   A pair with no history shape behind it is NOT flagged: finding
   brand-new conflicts is the detection layer's job (certify time and
   ask time), not this pass's. Candidates are flagged for a human,
   each citing the history entries that motivated it by id. A pattern
   match never makes a term contested, never records a conflict, and
   never changes what serving returns - this module performs no store
   writes at all; it consumes plain records and term objects.

2. **Training / guidance corpus.** The same history is exported as a
   corpus of collided definition pairs: category, both sides, and -
   for resolved conflicts - the outcome, parsed from the recorded
   resolution action (which names the side that was rejected or
   edited away; nothing is invented when the action cannot be
   parsed). The corpus is guidance for the PROPOSAL side only:
   generate/enrich negative examples, and the certify pre-check
   (:func:`certify_precheck`). Nothing from the corpus becomes
   certified, contested, or served without human certification.
   Serving stays deterministic and no model is consulted anywhere in
   this module.

Synthetic entries: planted/test conflicts are never training data
presented as real. Callers that know which history entries are
planted declare their ids (``synthetic_ids``); those entries are
marked ``synthetic: true`` in the export and excluded from the
guidance examples.

Cold start: history begins empty and accumulates only as real
contradictions are recorded and resolved. With no resolved,
non-synthetic entries the corpus status is ``insufficient-history`` -
an honest verdict, not a gap to be papered over by manufacturing
history.
"""

from __future__ import annotations

import re

from ontos import conflicts as _detection

RECURRING_MIN = 2  # a shape is "recurring" at >= 2 history entries

_ACTION_TARGET = re.compile(r"\('([^']+)',")


# ------------------------------------------------------------ clustering
def _binding_key_of(ev: dict) -> tuple:
    binding = ev["binding"]
    return (ev["kind"], binding["source_table"], binding["source_column"])


def _table_key_of(ev: dict) -> tuple:
    binding = ev["binding"]
    return (ev["kind"], binding["source_table"])


def cluster_history(evaluations: list[dict]) -> list[dict]:
    """Group history evaluation records by shape. Each cluster:
    {shape, key, count, recurring, conflict_ids}. Deterministic
    order: by shape, then key."""
    groups: dict[tuple, dict] = {}

    def add(shape: str, key: dict, ev: dict) -> None:
        ident = (shape, tuple(sorted(key.items(), key=lambda kv: str(kv[0]))))
        cluster = groups.setdefault(
            ident,
            {"shape": shape, "key": key, "count": 0,
             "recurring": False, "conflict_ids": []},
        )
        cluster["count"] += 1
        cluster["conflict_ids"].append(ev["conflict_id"])
        cluster["recurring"] = cluster["count"] >= RECURRING_MIN

    for ev in evaluations:
        binding = ev["binding"]
        add("binding",
            {"kind": ev["kind"], "source_table": binding["source_table"],
             "source_column": binding["source_column"]}, ev)
        add("table",
            {"kind": ev["kind"], "source_table": binding["source_table"]}, ev)
        add("category", {"category": ev["category"]}, ev)
        origins = tuple(sorted((ev["term_a"]["origin"], ev["term_b"]["origin"])))
        add("origin-pair", {"origins": origins}, ev)
        certifiers = tuple(
            sorted((ev["term_a"]["certified_by"], ev["term_b"]["certified_by"]),
                   key=lambda v: str(v))
        )
        add("certifier-pair", {"certifiers": certifiers}, ev)

    return [groups[k] for k in sorted(groups, key=lambda k: str(k))]


def _shape_indexes(evaluations: list[dict]):
    binding_ids: dict[tuple, list[int]] = {}
    table_ids: dict[tuple, list[int]] = {}
    for ev in evaluations:
        binding_ids.setdefault(_binding_key_of(ev), []).append(ev["conflict_id"])
        table_ids.setdefault(_table_key_of(ev), []).append(ev["conflict_id"])
    return binding_ids, table_ids


# ----------------------------------------------------------------- sweep
def find_candidates(evaluations: list[dict], certified_terms: list) -> list[dict]:
    """Sweep certified terms for history-motivated candidate conflicts.

    Read-only: decides from the records and term objects it is given
    and writes nothing. Pairs already recorded as OPEN conflicts are
    skipped - they are contested already, not candidates.
    """
    binding_ids, table_ids = _shape_indexes(evaluations)
    open_pairs = {
        frozenset((ev["term_a"]["name"], ev["term_b"]["name"]))
        for ev in evaluations if ev["status"] == "open"
    }
    certified = sorted(certified_terms, key=lambda t: t.name)
    candidates: list[dict] = []
    for i, a in enumerate(certified):
        for b in certified[i + 1:]:
            pair = frozenset((a.name, b.name))
            if pair in open_pairs:
                continue
            detail = _detection.conflict_detail(a, b)
            if detail is not None:
                binding_key = (a.kind, a.source_table, a.source_column)
                table_key = (a.kind, a.source_table)
                if binding_key in binding_ids:
                    shape, motivated = "binding", binding_ids[binding_key]
                elif table_key in table_ids:
                    shape, motivated = "table", table_ids[table_key]
                else:
                    continue  # no history behind it: detection's job
                candidates.append({
                    "candidate_type": "unrecorded-conflict",
                    "terms": [a.name, b.name],
                    "kind": a.kind,
                    "binding": {"source_table": a.source_table,
                                "source_column": a.source_column},
                    "category": _detection.conflict_category(a, b),
                    "detail": detail,
                    "shape": shape,
                    "motivated_by": sorted(motivated),
                })
                continue
            # Identical content under one binding is a duplicate, not a
            # conflict - unless history shows that binding colliding
            # again and again, in which case the duplicate pair is how
            # the next contradiction gets planted.
            key_a, key_b = _detection.binding_key(a), _detection.binding_key(b)
            if (
                key_a is not None and key_a == key_b and a.kind == b.kind
                and a.definition == b.definition
                and a.related_term == b.related_term
            ):
                binding_key = (a.kind, a.source_table, a.source_column)
                ids = binding_ids.get(binding_key, [])
                if len(ids) >= RECURRING_MIN:
                    table, column = key_a
                    binding = f"{table}.{column}" if column else table
                    candidates.append({
                        "candidate_type": "duplicate-on-collision-prone-binding",
                        "terms": [a.name, b.name],
                        "kind": a.kind,
                        "binding": {"source_table": a.source_table,
                                    "source_column": a.source_column},
                        "category": None,
                        "detail": (
                            f"certified {a.kind} terms '{a.name}' and "
                            f"'{b.name}' state identical content on "
                            f"{binding}, a binding with {len(ids)} "
                            "recorded conflict(s); duplicates diverge "
                            "the first time one side is edited"
                        ),
                        "shape": "binding",
                        "motivated_by": sorted(ids),
                    })
    return candidates


def run_evaluation(evaluations: list[dict], certified_terms: list) -> dict:
    """The full workstream-1 result over plain records: clusters and
    candidates, plus the history size they rest on."""
    return {
        "history_count": len(evaluations),
        "clusters": cluster_history(evaluations),
        "candidates": find_candidates(evaluations, certified_terms),
    }


# ---------------------------------------------------------------- corpus
def _outcome(ev: dict) -> tuple[str | None, str | None]:
    """(losing_side, surviving_side) for a resolved conflict, parsed
    from the recorded resolution action - the certify flow records
    actions as ``term rejected ('NAME', by ACTOR)`` / ``term edited
    ('NAME', by ACTOR)``, naming the side the human acted on. That
    side lost; the other survived. (None, None) when the conflict is
    open or the action does not name a side - never invented."""
    resolution = ev.get("resolution")
    if not resolution or not resolution.get("action"):
        return None, None
    match = _ACTION_TARGET.search(resolution["action"])
    if not match:
        return None, None
    acted_on = match.group(1)
    names = (ev["term_a"]["name"], ev["term_b"]["name"])
    if acted_on not in names:
        return None, None
    survivor = names[0] if acted_on == names[1] else names[1]
    return acted_on, survivor


def _guidance_text(ev: dict, losing: str | None, surviving: str | None) -> str:
    binding = ev["binding"]
    where = f"{binding['source_table']}.{binding['source_column']}" \
        if binding["source_column"] else str(binding["source_table"])
    a, b = ev["term_a"], ev["term_b"]
    if ev["status"] != "resolved":
        return (
            f"Certified {ev['kind']} terms '{a['name']}' and '{b['name']}' "
            f"both claim {where} with incompatible content "
            f"({ev['category']}); the conflict is still open and has no "
            "recorded outcome yet."
        )
    action = (ev.get("resolution") or {}).get("action")
    text = (
        f"Certified {ev['kind']} terms '{a['name']}' and '{b['name']}' both "
        f"claimed {where} with incompatible definitions ({ev['category']}): "
        f"\"{a['definition']}\" vs \"{b['definition']}\". "
        f"Resolution: {action}."
    )
    if losing and surviving:
        text += (
            f" The definition that survived is '{surviving}'s; do not "
            f"propose a definition for {where} that repeats '{losing}'s "
            "rejected text without resolving the difference."
        )
    return text


def build_corpus(history: list[dict], synthetic_ids=None) -> dict:
    """Build the guidance corpus from conflict records (the service /
    store `to_dict` form, each carrying its flat `evaluation` record).

    Entries are verified against the stored history by construction -
    every field is copied from the evaluation record, none derived
    from display text. Resolved, non-synthetic entries are the
    guidance examples; synthetic entries are marked and excluded;
    open entries carry no outcome and are not guidance either.
    """
    synthetic_ids = set(synthetic_ids or ())
    entries = []
    for record in sorted(history, key=lambda r: r["evaluation"]["conflict_id"]):
        ev = record["evaluation"]
        losing, surviving = _outcome(ev)
        entries.append({
            "conflict_id": ev["conflict_id"],
            "synthetic": ev["conflict_id"] in synthetic_ids,
            "status": ev["status"],
            "category": ev["category"],
            "kind": ev["kind"],
            "binding": ev["binding"],
            "term_a": ev["term_a"],
            "term_b": ev["term_b"],
            "detected_at": ev["detected_at"],
            "detection_point": ev["detection_point"],
            "surfaces_contested": ev["surfaces_contested"],
            "resolution": ev["resolution"],
            "losing_side": losing,
            "surviving_side": surviving,
            "guidance": _guidance_text(ev, losing, surviving),
        })
    guidance = [e for e in entries
                if e["status"] == "resolved" and not e["synthetic"]]
    excluded = [e for e in entries if e["synthetic"]]
    return {
        "format": "ontos-contradiction-corpus/1",
        "status": "ok" if guidance else "insufficient-history",
        "entry_count": len(entries),
        "entries": entries,
        "guidance_examples": guidance,
        "excluded_synthetic": excluded,
        "note": (
            "Proposal-side guidance only: nothing in this corpus is "
            "certified, contested, or served. Serving stays "
            "deterministic; a corpus entry changes nothing until a "
            "human certifies a term."
        ),
    }


# --------------------------------------------------------- certify check
def certify_precheck(term, evaluations: list[dict]) -> list[dict]:
    """Warn a certifier when the term they are about to certify
    touches recorded collision history. Two warning types:

    - ``collision-shape``: the term claims a binding where certified
      terms have collided before - the historical example is shown;
    - ``resurrected-definition``: the term's definition is the text
      that LOST a resolved conflict on that binding - certifying it
      unchanged repeats the recorded mistake.

    Warnings only: this never blocks certification and writes nothing.
    """
    key = _detection.binding_key(term)
    if key is None:
        return []
    warnings: list[dict] = []
    for ev in evaluations:
        if ev["kind"] != term.kind:
            continue
        binding = ev["binding"]
        if (binding["source_table"], binding["source_column"]) != key:
            continue
        a, b = ev["term_a"], ev["term_b"]
        warnings.append({
            "type": "collision-shape",
            "conflict_id": ev["conflict_id"],
            "message": (
                f"'{term.name}' claims "
                f"{binding['source_table']}.{binding['source_column']}, "
                f"where certified terms '{a['name']}' and '{b['name']}' "
                f"collided (conflict #{ev['conflict_id']}, "
                f"{ev['category']}): \"{a['definition']}\" vs "
                f"\"{b['definition']}\". Check this definition against "
                "that history before certifying."
            ),
        })
        losing, _surviving = _outcome(ev)
        if losing is not None:
            loser_side = a if a["name"] == losing else b
            if term.definition == loser_side["definition"]:
                warnings.append({
                    "type": "resurrected-definition",
                    "conflict_id": ev["conflict_id"],
                    "message": (
                        f"'{term.name}' carries the definition that lost "
                        f"conflict #{ev['conflict_id']} - it was the "
                        f"'{losing}' side, resolved by "
                        f"{(ev.get('resolution') or {}).get('action')}. "
                        "Certifying it unchanged repeats the recorded "
                        "mistake."
                    ),
                })
    return warnings
