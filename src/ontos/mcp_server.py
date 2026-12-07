"""The MCP server: the ask capability, exposed to any agent harness.

A stdio MCP server (official Python SDK) over the same certified store
the CLI uses. Tools:

- ``ask`` - answer a question from certified terms only, with the query
  and term-level certification provenance. Refusals are returned, not
  raised: an agent should see *why* a question cannot be served. A
  question depending on a contested term (two certified terms in
  conflict) returns a "contested" result carrying both sides of the
  conflict - the same result the CLI serves, never a clean answer.
- ``get_term`` - look up one term, labeled with its state (draft terms are
  visible here for review, clearly labeled; lookup is not serving), with
  any unresolved conflicts it is part of, and with its resolved-conflict
  history kept distinct from its current state.
- ``list_conflict_history`` - contradiction history as structured
  records (open and resolved), the read surface for later evaluation.
- ``evaluate_conflicts`` - the contradiction evaluation pass: cluster
  history by shape and flag candidate suspected conflicts in the
  current certified set. Read-only and proposal-side: a candidate is
  a flag for a human, never a contested state or a serving change.
- ``export_guidance_corpus`` - the guidance corpus built from conflict
  history (collided pairs, category, resolution outcome), for
  proposal-side consumers only.
- ``list_terms`` - list terms, optionally filtered by state.

The store path comes from ``--store`` / the ONTOS_STORE environment
variable, set when the server is launched (``ontos mcp-serve``).
"""

from __future__ import annotations

import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from ontos import service


def build_server(store_path: str | Path) -> FastMCP:
    store_path = str(store_path)
    server = FastMCP("ontos")

    @server.tool()
    def ask(question: str) -> dict:
        """Answer a question using certified ontology terms only.

        Returns the answer, the deterministic SQL that ran, and the terms
        used with their certification provenance - or a refusal naming the
        terms that are not certified yet, or a contested result carrying
        both sides of a conflict between certified terms.
        """
        return service.ask(store_path, question, surface="mcp")

    @server.tool()
    def list_conflict_history(term: str | None = None) -> list[dict]:
        """Contradiction history as structured records: every recorded
        conflict between certified terms (open and resolved), each with
        both sides' definitions, source mappings, proposer origins and
        certifiers, the conflict category, detection point and time,
        the surfaces it contested, and its resolution when resolved.
        History is append-only and retained after resolution - this is
        the read surface a later evaluation pass consumes. Read-only:
        nothing here can create, resolve, or delete a conflict."""
        return service.list_conflict_history(store_path, term)

    @server.tool()
    def evaluate_conflicts() -> dict:
        """Run the contradiction evaluation pass over this store:
        clusters of recorded conflict history by shape, candidate
        suspected conflicts in the current certified set (each citing
        the history entries that motivated it), and the guidance
        corpus's status. Read-only: candidates are flags for a human -
        nothing here contests, certifies, or changes a served answer."""
        return service.evaluate_conflicts(store_path)

    @server.tool()
    def export_guidance_corpus() -> dict:
        """Export the guidance corpus built from recorded conflict
        history: collided definition pairs, their category, and the
        resolution outcome where resolved. Proposal-side guidance
        only - nothing in the corpus is certified or served, and
        serving stays deterministic."""
        return service.export_guidance_corpus(store_path)

    @server.tool()
    def get_term(name: str) -> dict:
        """Look up one ontology term by name, labeled with its state."""
        return service.get_term(store_path, name)

    @server.tool()
    def list_terms(state: str | None = None) -> list[dict]:
        """List ontology terms, optionally filtered by state
        (draft / certified / rejected)."""
        return service.list_terms(store_path, state)

    return server


def run(store_path: str | Path | None = None) -> None:
    path = store_path or os.environ.get("ONTOS_STORE") or "ontology.db"
    build_server(path).run()  # stdio transport by default


if __name__ == "__main__":
    run()
