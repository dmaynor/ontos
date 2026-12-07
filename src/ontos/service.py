"""The service layer shared by the CLI and the MCP server.

Both surfaces open the store per call and go through exactly the same
code paths, so an agent asking over MCP gets the same gate, the same
deterministic queries, and the same provenance as a human at the CLI.
"""

from __future__ import annotations

from pathlib import Path

from ontos import evaluate as _evaluate
from ontos.apex_ask import answer_apex_question
from ontos.ask import answer_question
from ontos.store import Store


def ask(store_path: str | Path, question: str, surface: str = "service") -> dict:
    with Store(store_path) as store:
        result = answer_question(store, question, surface=surface)
        if result["status"] == "unsupported":
            # Not a slice-1 shape: try the APEX dataset's shapes. APEX
            # returns None when the question carries no APEX intent.
            apex_result = answer_apex_question(store, question, surface=surface)
            if apex_result is not None:
                return apex_result
        return result


def _with_conflicts(store: Store, term) -> dict:
    """A term's record plus its conflict state, current and historical
    kept distinct: `conflicts` holds OPEN conflicts (the term is
    contested now), `conflict_history` holds RESOLVED ones (history
    only - they contest nothing, and they are never deleted)."""
    data = term.to_dict()
    data["conflicts"] = [
        c.to_dict(store) for c in store.unresolved_conflicts_for(term.name)
    ]
    data["contested"] = bool(data["conflicts"])
    data["conflict_history"] = [
        c.to_dict(store) for c in store.conflict_history_for(term.name)
    ]
    return data


def list_conflict_history(
    store_path: str | Path, term: str | None = None, include_open: bool = True
) -> list[dict]:
    """Contradiction history as structured records - the consumption
    surface for a later evaluation pass. Returns conflict dicts (each
    carrying its flat `evaluation` record: both terms' ids, names,
    definitions, source mappings, proposer origins, certifiers,
    category, detection point/timestamp, surfaces contested, and the
    resolution when resolved). With `term`, only conflicts involving
    that term; resolved entries are always included - history is the
    point - and open ones unless `include_open` is false."""
    with Store(store_path) as store:
        conflicts = store.list_conflicts(include_resolved=True)
        out = []
        for c in conflicts:
            if term is not None and not c.involves(term):
                continue
            if not include_open and not c.is_resolved:
                continue
            out.append(c.to_dict(store))
        return out


def evaluate_conflicts(store_path: str | Path) -> dict:
    """The contradiction evaluation pass, workstream 1: cluster the
    recorded conflict history by shape and sweep the CURRENT certified
    terms for history-motivated candidate conflicts. Read-only - it
    records nothing, contests nothing, and changes no serving result;
    candidates are flags for a human, each citing the history entries
    that motivated it. `corpus_status` is workstream 2's cold-start
    verdict over the same history."""
    with Store(store_path) as store:
        history = [c.to_dict(store) for c in store.list_conflicts(include_resolved=True)]
        evaluations = [h["evaluation"] for h in history]
        result = _evaluate.run_evaluation(
            evaluations, store.list_terms(state="certified")
        )
        result["corpus_status"] = _evaluate.build_corpus(history)["status"]
        return result


def export_guidance_corpus(
    store_path: str | Path, synthetic_ids=None
) -> dict:
    """The contradiction evaluation pass, workstream 2: the guidance
    corpus built from recorded conflict history - collided definition
    pairs, category, and (for resolved conflicts) the outcome parsed
    from the recorded resolution action. Proposal-side only: nothing
    in the corpus is certified, contested, or served. Entries whose
    ids are declared in `synthetic_ids` (planted/test conflicts) are
    marked synthetic and excluded from the guidance examples."""
    with Store(store_path) as store:
        history = [c.to_dict(store) for c in store.list_conflicts(include_resolved=True)]
        return _evaluate.build_corpus(history, synthetic_ids=synthetic_ids)


def certify_precheck(store_path: str | Path, name: str) -> list[dict]:
    """Warnings for a certifier about to certify `name`: recorded
    collision shapes the term touches, and definitions that already
    lost a resolved conflict. Warnings only - never a block, and
    read-only. An absent term has no pre-check (certify itself will
    report the absence)."""
    with Store(store_path) as store:
        term = store.get_term(name)
        if term is None:
            return []
        evaluations = [
            c.evaluation_record(store)
            for c in store.list_conflicts(include_resolved=True)
        ]
        return _evaluate.certify_precheck(term, evaluations)


def get_term(store_path: str | Path, name: str) -> dict:
    with Store(store_path) as store:
        term = store.get_term(name)
        if term is None:
            return {"name": name, "state": "absent", "note": "no such term in the ontology store"}
        return _with_conflicts(store, term)


def list_terms(store_path: str | Path, state: str | None = None) -> list[dict]:
    with Store(store_path) as store:
        return [_with_conflicts(store, t) for t in store.list_terms(state=state)]
