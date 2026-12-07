"""Contradiction evaluation pass: cluster contradiction history by
shape, sweep the current certified set for history-motivated candidate
conflicts, and export a proposal-side guidance corpus.

Hard boundaries under test:
- Candidates are FLAGGED for a human only. The sweep is read-only: it
  never records a conflict, never makes a term contested, and never
  changes what serving returns.
- The corpus is proposal-side guidance. Nothing in it certifies,
  contests, or serves anything.
- Planted/synthetic conflicts are marked synthetic in the export when
  their ids are declared, and are excluded from guidance examples -
  they are never training data presented as real.
- Cold start is honest: a store with no recorded history evaluates to
  "insufficient-history", not to manufactured findings.
"""

import asyncio
import json
import os
import subprocess
import sys

from conftest import CERTIFY_SUBSET_A, certify

from ontos import evaluate, service
from ontos.store import Store, Term

SEVERITY_QUESTION = "findings by severity"
CHALLENGER = "finding.severity_level"
CHALLENGER_DEF = "Severity is a numeric urgency score from 1 to 5, 5 highest."
SECOND = "finding.severity_band"
SECOND_DEF = "Severity is a band: red, amber, or green."


# ------------------------------------------------------------ planting
def add_term(store_path, name, kind, definition, table, column, related=None):
    with Store(store_path) as s:
        s.upsert_term(
            Term(
                name=name, kind=kind, definition=definition, origin="human",
                source_table=table, source_column=column, related_term=related,
            )
        )


def add_certified_bypass(store_path, name, kind, definition, table, column,
                         related=None):
    """Plant a term directly in the certified state, bypassing the
    certify-time detection point - the shape of a store whose terms
    were certified before conflict recording existed, or whose
    conflict was never recorded because no ask ever depended on it."""
    with Store(store_path) as s:
        s.upsert_term(
            Term(
                name=name, kind=kind, definition=definition, origin="human",
                state="certified", source_table=table, source_column=column,
                related_term=related,
            )
        )


def make_history(store_path, challengers=(CHALLENGER,)):
    """Create resolved contradiction history on findings.severity via
    the real certify flow. Returns the history entries (service form)."""
    certify(store_path, ["finding", "finding.severity"])
    defs = {CHALLENGER: CHALLENGER_DEF, SECOND: SECOND_DEF}
    for name in challengers:
        add_term(store_path, name, "attribute", defs[name], "findings", "severity")
        certify(store_path, [name], by="Second Certifier")
        result = service.ask(store_path, SEVERITY_QUESTION)
        assert result["status"] == "contested"
        with Store(store_path) as s:
            s.reject(name, "Resolver")
    return service.list_conflict_history(store_path, term="finding.severity")


def _cli(store, *argv):
    return subprocess.run(
        [sys.executable, "-m", "ontos", "--store", str(store), *argv],
        capture_output=True, text=True,
    )


# -------------------------------------------------------------- clusters
def test_clusters_group_history_by_shape(workspace):
    history = make_history(workspace["store"], challengers=(CHALLENGER, SECOND))
    assert len(history) == 2
    ids = {h["id"] for h in history}

    clusters = evaluate.cluster_history([h["evaluation"] for h in history])
    by_shape = {(c["shape"], tuple(sorted(c["key"].items()))): c for c in clusters}

    binding = by_shape[("binding", (("kind", "attribute"),
                                    ("source_column", "severity"),
                                    ("source_table", "findings")))]
    assert binding["count"] == 2 and binding["recurring"] is True
    assert set(binding["conflict_ids"]) == ids

    category = by_shape[("category", (("category", "definition-mismatch"),))]
    assert category["count"] == 2

    origins = by_shape[("origin-pair", (("origins", ("human", "template")),))]
    assert origins["count"] == 2


# ---------------------------------------------------------------- sweep
def test_sweep_finds_unrecorded_conflict_matching_history_shape(workspace):
    store = workspace["store"]
    history = make_history(store)
    history_id = history[0]["id"]

    # A strict collision on the same table, planted past detection.
    add_certified_bypass(store, "finding.title_text", "attribute",
                         "The title is a short display label.", "findings", "title")
    add_certified_bypass(store, "finding.title_label", "attribute",
                         "The title is the full legal name of the finding.",
                         "findings", "title")

    result = service.evaluate_conflicts(store)
    candidates = result["candidates"]
    assert len(candidates) == 1
    cand = candidates[0]
    assert cand["candidate_type"] == "unrecorded-conflict"
    assert cand["terms"] == ["finding.title_label", "finding.title_text"]
    assert cand["category"] == "definition-mismatch"
    assert cand["motivated_by"] == [history_id]

    # The sweep is read-only: nothing recorded, nothing contested,
    # serving untouched.
    with Store(store) as s:
        assert s.list_conflicts() == []
        assert len(s.list_conflicts(include_resolved=True)) == 1
    assert service.get_term(store, "finding.title_text")["contested"] is False
    assert service.ask(store, SEVERITY_QUESTION)["status"] == "answered"


def test_sweep_flags_duplicate_on_collision_prone_binding(workspace):
    store = workspace["store"]
    history = make_history(store, challengers=(CHALLENGER, SECOND))
    history_ids = {h["id"] for h in history}
    with Store(store) as s:
        original_def = s.get_term("finding.severity").definition

    for name in ("finding.severity_copy", "finding.severity_mirror"):
        add_certified_bypass(store, name, "attribute", original_def,
                             "findings", "severity")

    result = service.evaluate_conflicts(store)
    dup = [c for c in result["candidates"]
           if c["candidate_type"] == "duplicate-on-collision-prone-binding"]
    assert dup, result["candidates"]
    pair = [c for c in dup
            if c["terms"] == ["finding.severity_copy", "finding.severity_mirror"]]
    assert len(pair) == 1
    assert set(pair[0]["motivated_by"]) == history_ids


def test_sweep_does_not_flag_non_collisions(workspace):
    store = workspace["store"]
    make_history(store)
    certify(store, CERTIFY_SUBSET_A)
    # The generated certified set on its own: no candidates.
    assert service.evaluate_conflicts(store)["candidates"] == []

    # Different kinds claiming one column are complementary. (Planted
    # on findings.created_at, which no certified term claims - an
    # attribute planted on findings.title would collide with the
    # certified finding.title itself, and the sweep would be right to
    # flag it.)
    add_certified_bypass(store, "finding.created_attr_x", "attribute",
                         "A created-at attribute.", "findings", "created_at")
    add_certified_bypass(store, "finding.created_rel_x", "relationship",
                         "A created-at relationship.", "findings", "created_at",
                         related="run")
    # A strict collision on a table with NO history shape behind it is
    # the detection layer's business, not the evaluation sweep's.
    add_certified_bypass(store, "event.when_a", "attribute",
                         "When it happened, in UTC.", "events", "occurred_at")
    add_certified_bypass(store, "event.when_b", "attribute",
                         "When it happened, local time.", "events", "occurred_at")
    # Identical duplicates on a binding with no recurring history.
    add_certified_bypass(store, "event.time_a", "attribute",
                         "The event timestamp.", "events", "occurred_at")
    add_certified_bypass(store, "event.time_b", "attribute",
                         "The event timestamp.", "events", "occurred_at")

    assert service.evaluate_conflicts(store)["candidates"] == []


# ---------------------------------------------------------------- corpus
def test_corpus_export_matches_history_field_by_field(workspace):
    store = workspace["store"]
    history = make_history(store)
    entry = history[0]
    ev = entry["evaluation"]

    corpus = service.export_guidance_corpus(store)
    assert corpus["status"] == "ok"
    assert corpus["entry_count"] == 1
    (exported,) = corpus["entries"]
    assert exported["conflict_id"] == entry["id"]
    assert exported["synthetic"] is False
    assert exported["status"] == "resolved"
    assert exported["category"] == ev["category"] == "definition-mismatch"
    assert exported["kind"] == ev["kind"]
    assert exported["binding"] == ev["binding"] == {
        "source_table": "findings", "source_column": "severity"}
    for side in ("term_a", "term_b"):
        assert exported[side] == ev[side]
    assert exported["detected_at"] == ev["detected_at"]
    assert exported["detection_point"] == ev["detection_point"]
    assert exported["resolution"] == ev["resolution"]
    # The rejected side lost; the incumbent survived. Parsed from the
    # recorded resolution action, never invented.
    assert exported["losing_side"] == CHALLENGER
    assert exported["surviving_side"] == "finding.severity"
    assert "findings.severity" in exported["guidance"]
    assert corpus["guidance_examples"] == [exported]
    assert corpus["excluded_synthetic"] == []


def test_corpus_marks_synthetic_and_excludes_it_from_guidance(workspace):
    store = workspace["store"]
    history = make_history(store)
    planted_id = history[0]["id"]

    corpus = service.export_guidance_corpus(store, synthetic_ids={planted_id})
    (exported,) = corpus["entries"]
    assert exported["synthetic"] is True
    assert corpus["guidance_examples"] == []
    assert [e["conflict_id"] for e in corpus["excluded_synthetic"]] == [planted_id]
    assert corpus["status"] == "insufficient-history"


def test_corpus_open_conflict_has_no_outcome(workspace):
    store = workspace["store"]
    certify(store, ["finding", "finding.severity"])
    add_term(store, CHALLENGER, "attribute", CHALLENGER_DEF, "findings", "severity")
    certify(store, [CHALLENGER], by="Second Certifier")

    corpus = service.export_guidance_corpus(store)
    (exported,) = corpus["entries"]
    assert exported["status"] == "open"
    assert exported["resolution"] is None
    assert exported["surviving_side"] is None
    assert exported["losing_side"] is None
    assert corpus["guidance_examples"] == []


# --------------------------------------------------------- certify check
def test_certify_precheck_warns_on_recorded_collision_shape(workspace):
    store = workspace["store"]
    history = make_history(store)
    history_id = history[0]["id"]
    add_term(store, "finding.severity_rank", "attribute",
             "Severity ranked from most to least urgent.", "findings", "severity")

    warnings = service.certify_precheck(store, "finding.severity_rank")
    shape = [w for w in warnings if w["type"] == "collision-shape"]
    assert len(shape) == 1
    assert shape[0]["conflict_id"] == history_id
    assert CHALLENGER_DEF in shape[0]["message"]

    # The CLI certify flow shows the warning and still certifies -
    # a warning, never a block. Real detection then takes over.
    proc = _cli(store, "certify", "--as", "Third Certifier",
                "--accept", "finding.severity_rank")
    assert proc.returncode == 0
    assert "PRE-CHECK" in proc.stdout
    assert CHALLENGER_DEF in proc.stdout
    assert "CONTESTED" in proc.stdout


def test_certify_precheck_flags_resurrected_losing_definition(workspace):
    store = workspace["store"]
    make_history(store)
    add_term(store, "finding.severity_score", "attribute",
             CHALLENGER_DEF, "findings", "severity")

    warnings = service.certify_precheck(store, "finding.severity_score")
    kinds = {w["type"] for w in warnings}
    assert "resurrected-definition" in kinds


def test_certify_precheck_quiet_without_history(workspace):
    store = workspace["store"]
    add_term(store, "finding.severity_rank", "attribute",
             "Severity ranked.", "findings", "severity")
    assert service.certify_precheck(store, "finding.severity_rank") == []


# -------------------------------------------------------------- cold start
def test_evaluate_cold_start_is_honest(workspace):
    store = workspace["store"]
    certify(store, CERTIFY_SUBSET_A)

    result = service.evaluate_conflicts(store)
    assert result["history_count"] == 0
    assert result["clusters"] == []
    assert result["candidates"] == []
    assert result["corpus_status"] == "insufficient-history"

    corpus = service.export_guidance_corpus(store)
    assert corpus["status"] == "insufficient-history"
    assert corpus["entries"] == []
    assert corpus["guidance_examples"] == []


def test_cli_evaluate_json(workspace):
    store = workspace["store"]
    make_history(store)
    add_certified_bypass(store, "finding.title_text", "attribute",
                         "The title is a short display label.", "findings", "title")
    add_certified_bypass(store, "finding.title_label", "attribute",
                         "The title is the full legal name of the finding.",
                         "findings", "title")

    proc = _cli(store, "evaluate", "--json")
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["history_count"] == 1
    assert len(payload["candidates"]) == 1
    # Still read-only from the CLI surface too.
    with Store(store) as s:
        assert s.list_conflicts() == []


# ------------------------------------------------------------------- MCP
def _mcp_payload(result):
    if getattr(result, "structuredContent", None):
        return result.structuredContent
    return json.loads(result.content[0].text)


async def _mcp_call(store_path, tool, arguments):
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    env = None
    if "PYTHONPATH" in os.environ:
        from mcp.client.stdio import get_default_environment

        env = {**get_default_environment(), "PYTHONPATH": os.environ["PYTHONPATH"]}
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "ontos", "--store", str(store_path), "mcp-serve"],
        env=env,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            return _mcp_payload(await session.call_tool(tool, arguments))


def test_evaluation_surfaces_over_mcp(workspace):
    store = workspace["store"]
    make_history(store)
    add_certified_bypass(store, "finding.title_text", "attribute",
                         "The title is a short display label.", "findings", "title")
    add_certified_bypass(store, "finding.title_label", "attribute",
                         "The title is the full legal name of the finding.",
                         "findings", "title")

    payload = asyncio.run(_mcp_call(store, "evaluate_conflicts", {}))
    result = payload.get("result", payload) if isinstance(payload, dict) else payload
    assert result["history_count"] == 1
    assert [c["terms"] for c in result["candidates"]] == [
        ["finding.title_label", "finding.title_text"]]

    payload = asyncio.run(_mcp_call(store, "export_guidance_corpus", {}))
    corpus = payload.get("result", payload) if isinstance(payload, dict) else payload
    assert corpus["entry_count"] == 1
    assert corpus["guidance_examples"][0]["losing_side"] == CHALLENGER
