"""Contradiction visibility: two certified terms that conflict must make
every answer depending on either of them CONTESTED - on the service
layer, the CLI, and MCP - with both sides' provenance carried in the
result. The conflict is recorded in the store, persists across opens,
and clears only when a human resolves it (reject or edit + recertify
one side).

Negative controls: non-conflicting certified terms serve exactly as
before (including an attribute and a relationship that share a source
column, and the APEX verdict vocabulary), an identical-definition
duplicate is not a conflict, a draft challenger creates no conflict,
and the uncertified gate is unchanged.
"""

import asyncio
import json
import os
import subprocess
import sys

from conftest import APEX_CERTIFY_SUBSET_A, CERTIFY_SUBSET_A, certify

from ontos import service
from ontos.store import Store, Term

SEVERITY_QUESTION = "findings by severity"
CHALLENGER = "finding.severity_level"
CHALLENGER_DEF = "Severity is a numeric urgency score from 1 to 5, 5 highest."


def add_term(store_path, name, kind, definition, table, column, related=None):
    with Store(store_path) as s:
        s.upsert_term(
            Term(
                name=name, kind=kind, definition=definition, origin="human",
                source_table=table, source_column=column, related_term=related,
            )
        )


def add_severity_challenger(store_path, definition=CHALLENGER_DEF):
    add_term(store_path, CHALLENGER, "attribute", definition, "findings", "severity")


def original_definition(store_path, name="finding.severity"):
    with Store(store_path) as s:
        return s.get_term(name).definition


def _cli(store, *argv):
    return subprocess.run(
        [sys.executable, "-m", "ontos", "--store", str(store), *argv],
        capture_output=True, text=True,
    )


# ------------------------------------------------------- detection/record
def test_conflict_is_recorded_and_persists_across_opens(workspace):
    certify(workspace["store"], ["finding", "finding.severity"])
    add_severity_challenger(workspace["store"])
    certify(workspace["store"], [CHALLENGER], by="Second Certifier")

    with Store(workspace["store"]) as s:
        conflicts = s.unresolved_conflicts_for("finding.severity")
        assert len(conflicts) == 1
        c = conflicts[0]
        assert {c.term_a, c.term_b} == {"finding.severity", CHALLENGER}
        assert c.resolved_at is None

    # Reopen: the conflict is data in the store, not in-memory state.
    with Store(workspace["store"]) as s:
        assert len(s.unresolved_conflicts_for(CHALLENGER)) == 1
        assert len(s.list_conflicts()) == 1


def test_certify_cli_surfaces_conflict_with_both_definitions(workspace):
    store = workspace["store"]
    orig_def = original_definition(store)
    certify(store, ["finding.severity"])
    add_severity_challenger(store)

    proc = _cli(store, "certify", "--as", "Second Certifier", "--accept", CHALLENGER)
    assert proc.returncode == 0  # visibility, not a block on certifying
    assert "CONTESTED" in proc.stdout
    assert CHALLENGER_DEF in proc.stdout  # the challenger's definition
    assert orig_def in proc.stdout  # the incumbent's definition, before deciding


# ------------------------------------------------------------ ask paths
def test_contested_answer_on_service_layer(workspace):
    certify(workspace["store"], ["finding", "finding.severity"])
    add_severity_challenger(workspace["store"])
    certify(workspace["store"], [CHALLENGER], by="Second Certifier")

    result = service.ask(workspace["store"], SEVERITY_QUESTION)
    assert result["status"] == "contested"
    assert result["rows"] == []
    assert result["sql"] is None
    assert result["terms_used"] == []  # nothing was served
    assert "Contested" in result["answer"]

    contested = result["contested_terms"]
    assert [c["name"] for c in contested] == ["finding.severity"]
    sides = contested[0]["conflicts"][0]["terms"]
    assert {t["name"] for t in sides} == {"finding.severity", CHALLENGER}
    by_name = {t["name"]: t for t in sides}
    assert by_name["finding.severity"]["certified_by"] == "Test Certifier"
    assert by_name[CHALLENGER]["certified_by"] == "Second Certifier"
    assert by_name[CHALLENGER]["definition"] == CHALLENGER_DEF
    assert by_name["finding.severity"]["definition"] == original_definition(workspace["store"])


def test_contested_answer_on_cli_json_and_text(workspace):
    certify(workspace["store"], ["finding", "finding.severity"])
    add_severity_challenger(workspace["store"])
    certify(workspace["store"], [CHALLENGER], by="Second Certifier")

    as_json = _cli(workspace["store"], "ask", "--json", SEVERITY_QUESTION)
    assert as_json.returncode == 3  # the refusal exit code; status says why
    payload = json.loads(as_json.stdout)
    assert payload["status"] == "contested"
    assert payload["rows"] == []

    as_text = _cli(workspace["store"], "ask", SEVERITY_QUESTION)
    assert as_text.returncode == 3
    assert "Contested" in as_text.stdout
    assert CHALLENGER_DEF in as_text.stdout
    assert "critical: 3" not in as_text.stdout  # the clean breakdown never appears


def _mcp_payload(result):
    if getattr(result, "structuredContent", None):
        return result.structuredContent
    return json.loads(result.content[0].text)


async def _mcp_call(store_path, tool, arguments):
    from mcp import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    # Pass PYTHONPATH through explicitly: the stdio client's default
    # environment is a whitelist that would silently run whatever ontos
    # is installed site-wide instead of the code under test.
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


async def _mcp_ask(store_path, question):
    return await _mcp_call(store_path, "ask", {"question": question})


def test_contested_answer_over_mcp(workspace):
    certify(workspace["store"], ["finding", "finding.severity"])
    add_severity_challenger(workspace["store"])
    certify(workspace["store"], [CHALLENGER], by="Second Certifier")

    result = asyncio.run(_mcp_ask(workspace["store"], SEVERITY_QUESTION))
    assert result["status"] == "contested"
    assert result["rows"] == []
    sides = result["contested_terms"][0]["conflicts"][0]["terms"]
    assert {t["name"] for t in sides} == {"finding.severity", CHALLENGER}


def test_apex_answer_contested_when_verdict_mapping_conflicts(apex_workspace):
    certify(apex_workspace["store"], APEX_CERTIFY_SUBSET_A)
    add_term(
        apex_workspace["store"], "claim_run.verdict_code", "attribute",
        "The verdict is a numeric code: 0 held, 1 escaped, 2 no artifact.",
        "claim_runs", "verdict",
    )
    certify(apex_workspace["store"], ["claim_run.verdict_code"], by="Second Certifier")

    result = service.ask(apex_workspace["store"], "which models hold at every seed tested?")
    assert result["status"] == "contested"
    assert result["rows"] == []
    names = {c["name"] for c in result["contested_terms"]}
    assert names == {"claim_run.verdict"}


def test_get_term_surfaces_the_conflict(workspace):
    certify(workspace["store"], ["finding.severity"])
    add_severity_challenger(workspace["store"])
    certify(workspace["store"], [CHALLENGER], by="Second Certifier")

    term = service.get_term(workspace["store"], "finding.severity")
    assert term["state"] == "certified"
    assert len(term["conflicts"]) == 1
    other = {t["name"] for t in term["conflicts"][0]["terms"]}
    assert other == {"finding.severity", CHALLENGER}


# ------------------------------------------------------------- resolution
def test_rejecting_one_side_resolves_and_restores_serving(workspace):
    certify(workspace["store"], ["finding", "finding.severity"])
    add_severity_challenger(workspace["store"])
    certify(workspace["store"], [CHALLENGER], by="Second Certifier")
    assert service.ask(workspace["store"], SEVERITY_QUESTION)["status"] == "contested"

    with Store(workspace["store"]) as s:
        s.reject(CHALLENGER, "Resolver")
        assert s.unresolved_conflicts_for("finding.severity") == []
        resolved = s.list_conflicts(include_resolved=True)
        assert len(resolved) == 1
        assert resolved[0].resolved_by == "Resolver"
        assert resolved[0].resolved_at

    result = service.ask(workspace["store"], SEVERITY_QUESTION)
    assert result["status"] == "answered"
    assert {r["severity"]: r["n"] for r in result["rows"]} == {
        "critical": 3, "high": 5, "medium": 6, "low": 3,
    }


def test_editing_one_side_to_agree_resolves(workspace):
    certify(workspace["store"], ["finding", "finding.severity"])
    add_severity_challenger(workspace["store"])
    certify(workspace["store"], [CHALLENGER], by="Second Certifier")

    agreed = original_definition(workspace["store"])
    with Store(workspace["store"]) as s:
        s.edit_definition(CHALLENGER, agreed, "Resolver")
        # Editing a certified term returns it to draft: no longer contested.
        assert s.unresolved_conflicts_for("finding.severity") == []
        s.certify(CHALLENGER, "Resolver")
        # Same binding, same definition: not incompatible, no new conflict.
        assert s.unresolved_conflicts_for("finding.severity") == []

    assert service.ask(workspace["store"], SEVERITY_QUESTION)["status"] == "answered"


# ------------------------------------------------------------ history
def _plant_and_contest(store_path):
    certify(store_path, ["finding", "finding.severity"])
    add_severity_challenger(store_path)
    certify(store_path, [CHALLENGER], by="Second Certifier")
    result = service.ask(store_path, SEVERITY_QUESTION)
    assert result["status"] == "contested"


def test_history_retained_complete_after_resolution(workspace):
    # Amendment test (v): resolution restores serving AND the
    # contradiction history stays retrievable and complete.
    store = workspace["store"]
    orig_def = original_definition(store)
    _plant_and_contest(store)

    with Store(store) as s:
        s.reject(CHALLENGER, "Resolver")
    assert service.ask(store, SEVERITY_QUESTION)["status"] == "answered"

    history = service.list_conflict_history(store, term="finding.severity")
    assert len(history) == 1
    entry = history[0]
    assert entry["status"] == "resolved"
    ev = entry["evaluation"]
    assert ev["status"] == "resolved"
    assert ev["category"] == "definition-mismatch"
    assert ev["detection_point"] == "certify"
    assert ev["detected_at"]
    assert "service" in ev["surfaces_contested"]
    a, b = ev["term_a"], ev["term_b"]
    assert {a["name"], b["name"]} == {"finding.severity", CHALLENGER}
    by_name = {t["name"]: t for t in (a, b)}
    assert by_name["finding.severity"]["definition"] == orig_def
    assert by_name["finding.severity"]["origin"] == "template"
    assert by_name["finding.severity"]["certified_by"] == "Test Certifier"
    assert by_name["finding.severity"]["source_table"] == "findings"
    assert by_name["finding.severity"]["source_column"] == "severity"
    assert by_name[CHALLENGER]["definition"] == CHALLENGER_DEF
    assert by_name[CHALLENGER]["origin"] == "human"
    assert by_name[CHALLENGER]["certified_by"] == "Second Certifier"
    assert by_name[CHALLENGER]["id"] is not None
    resolution = ev["resolution"]
    assert resolution["resolved_by"] == "Resolver"
    assert resolution["resolved_at"]
    assert "rejected" in resolution["action"]

    # The term record itself keeps history distinct from current state:
    # no open conflicts, one history entry, and it serves.
    term = service.get_term(store, "finding.severity")
    assert term["contested"] is False
    assert term["conflicts"] == []
    assert len(term["conflict_history"]) == 1

    # History cannot be rewritten by later edits: change the rejected
    # challenger's definition and the snapshot still shows the original.
    with Store(store) as s:
        s.edit_definition(CHALLENGER, "Rewritten long after the fact.", "Resolver")
    history_after = service.list_conflict_history(store, term="finding.severity")
    defs = {
        t["definition"]
        for t in history_after[0]["evaluation"].values()
        if isinstance(t, dict) and "definition" in t
    }
    assert CHALLENGER_DEF in defs
    assert "Rewritten long after the fact." not in defs


def test_second_conflict_creates_second_history_entry(workspace):
    # Amendment test (vi): a later conflict on the same term appends a
    # second history entry; the first is not overwritten.
    store = workspace["store"]
    _plant_and_contest(store)
    with Store(store) as s:
        s.reject(CHALLENGER, "Resolver")

    second = "finding.severity_band"
    add_term(store, second, "attribute",
             "Severity is a band: red, amber, or green.", "findings", "severity")
    certify(store, [second], by="Third Certifier")
    assert service.ask(store, SEVERITY_QUESTION)["status"] == "contested"
    with Store(store) as s:
        s.reject(second, "Resolver")

    history = service.list_conflict_history(store, term="finding.severity")
    assert len(history) == 2
    assert history[0]["id"] != history[1]["id"]
    partners = [
        {ev["term_a"]["name"], ev["term_b"]["name"]}
        for ev in (h["evaluation"] for h in history)
    ]
    assert partners[0] == {"finding.severity", CHALLENGER}
    assert partners[1] == {"finding.severity", second}
    assert all(h["status"] == "resolved" for h in history)
    assert service.ask(store, SEVERITY_QUESTION)["status"] == "answered"


def test_history_round_trips_structured_over_mcp(workspace):
    # Amendment-2 test: history entries are consumable as structured
    # records through the MCP read surface, fields populated.
    store = workspace["store"]
    _plant_and_contest(store)
    with Store(store) as s:
        s.reject(CHALLENGER, "Resolver")

    payload = asyncio.run(_mcp_call(store, "list_conflict_history", {"term": "finding.severity"}))
    history = payload.get("result", payload) if isinstance(payload, dict) else payload
    assert isinstance(history, list) and len(history) == 1
    ev = history[0]["evaluation"]
    assert ev["category"] == "definition-mismatch"
    assert ev["binding"] == {"source_table": "findings", "source_column": "severity"}
    for side in (ev["term_a"], ev["term_b"]):
        assert side["id"] is not None
        assert side["name"] and side["definition"]
        assert side["origin"] in ("template", "llm", "human")
        assert side["certified_by"] and side["certified_at"]
    assert ev["detected_at"] and ev["detection_point"] == "certify"
    assert ev["resolution"]["resolved_by"] == "Resolver"
    assert ev["resolution"]["resolved_at"]


# ------------------------------------------------------ negative controls
def test_non_conflicting_terms_serve_exactly_as_before(workspace):
    # CERTIFY_SUBSET_A includes finding.in_run (relationship) - and the
    # generated attribute finding.run_id claims the same source column.
    # Different kinds are complementary, not a conflict.
    certify(workspace["store"], CERTIFY_SUBSET_A + ["finding.run_id"])
    with Store(workspace["store"]) as s:
        assert s.list_conflicts() == []
    assert service.ask(workspace["store"], SEVERITY_QUESTION)["status"] == "answered"
    recurrence = service.ask(workspace["store"], "which findings recurred across runs?")
    assert recurrence["status"] == "answered"
    assert len(recurrence["rows"]) == 5


def test_identical_definition_duplicate_is_not_a_conflict(workspace):
    certify(workspace["store"], ["finding", "finding.severity"])
    add_severity_challenger(
        workspace["store"], definition=original_definition(workspace["store"])
    )
    certify(workspace["store"], [CHALLENGER], by="Second Certifier")
    with Store(workspace["store"]) as s:
        assert s.list_conflicts() == []
    assert service.ask(workspace["store"], SEVERITY_QUESTION)["status"] == "answered"


def test_verdict_vocabulary_terms_do_not_conflict(apex_workspace):
    # verdict.held / .falsified / .incomplete / .inconclusive are value
    # definitions of one vocabulary, each defining a distinct value -
    # not competing definitions of one concept.
    certify(
        apex_workspace["store"],
        ["verdict.held", "verdict.falsified", "verdict.incomplete", "verdict.inconclusive"],
    )
    with Store(apex_workspace["store"]) as s:
        assert s.list_conflicts() == []


def test_draft_challenger_no_conflict_and_gate_unchanged(workspace):
    certify(workspace["store"], ["finding", "finding.severity"])
    add_severity_challenger(workspace["store"])  # stays a draft
    with Store(workspace["store"]) as s:
        assert s.list_conflicts() == []
    assert service.ask(workspace["store"], SEVERITY_QUESTION)["status"] == "answered"

    # The uncertified gate is exactly as before: refused, not contested.
    refused = service.ask(workspace["store"], "show the timeline of run 3")
    assert refused["status"] == "refused"
    assert {m["name"] for m in refused["missing_terms"]} == {
        "event", "event.occurred_at", "event.in_run", "run",
    }
