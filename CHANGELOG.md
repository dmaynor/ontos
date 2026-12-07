# Changelog

All notable changes to Ontos are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Contradiction evaluation pass (`docs/contradiction-evaluation.md`):
  conflict history is clustered by shape (source binding, source
  table, category, proposer-origin pair, certifier pair) and the
  current certified set is swept deterministically for two candidate
  types — strict conflicts that were never recorded but match a
  history shape, and identical duplicates on a recurring-collision
  binding. Candidates cite the history entries that motivated them
  and are **flagged for a human only**: the sweep is read-only, makes
  nothing contested, and changes no served answer. Surfaces:
  `service.evaluate_conflicts`, the MCP `evaluate_conflicts` tool,
  and `ontos evaluate`. The history is also exported as a guidance
  corpus (`ontos corpus`, MCP `export_guidance_corpus`) — collided
  definition pairs with category and, for resolved conflicts, the
  outcome parsed from the recorded resolution action — for
  proposal-side consumers: generate/enrich guidance (negative
  examples; the export and its integration point ship here, enrich's
  prompt contract is not rewired) and a **certify pre-check** that
  warns, without ever blocking, when a term being certified matches a
  recorded collision shape or carries a definition that already lost
  a resolved conflict. Planted/synthetic history entries can be
  declared by id, are marked `synthetic`, and are excluded from the
  guidance examples. Cold start is stated plainly: both shipped demo
  stores contain zero recorded conflicts, so the corpus status there
  is `insufficient-history` and the sweep finds nothing — the
  machinery is proven on planted test stores, and no history was
  manufactured. Serving stays deterministic; no model is consulted
  anywhere in the pass.
- Contradiction visibility in serving (`docs/contested-terms.md`):
  two certified terms that conflict — same kind, same source binding,
  incompatible certified definition or relationship target — are
  detected at certification time (the certifier sees both definitions,
  both certifiers; certification is surfaced, not blocked) and at ask
  time. An answer depending on a contested term returns a structured
  `contested` result carrying both sides' definitions, source
  mappings, and certification provenance — never a clean answer, never
  a silent pick — identically on the service layer, the CLI (`ask`
  exit 3, as for refusals), and MCP. Conflicts are recorded in the
  store and clear only by human resolution (reject, or edit +
  re-certify, one side). **Contradiction history is append-only and
  retained after resolution, for historical/audit purposes**: both
  sides are snapshotted at detection, the record carries detection
  point/time, the surfaces it contested, and the resolution action,
  resolver, and time; resolved history is kept distinct from current
  state on every surface, and no operation deletes it. History is
  also stored in structured, machine-evaluable form (a flat
  `evaluation` record per conflict, readable via
  `service.list_conflict_history` and the MCP `list_conflict_history`
  tool) for a later evaluation pass — intended to identify further
  contradictions and to inform the proposal step; serving stays
  deterministic and no evaluation output becomes certified without a
  human. The evaluation pass itself is not part of this change.
- FALLSCRIPT kill-criterion experiment (`src/ontos/degrade.py`,
  `scripts/fallscript_experiment.py`, `docs/fallscript-ontos-test.md`):
  precomputed fallback conclusions for certified terms, tested against
  reconstruction from the provenance/dependency graph under missing,
  invalidated, and contradictory evidence loss (kept strictly
  separate). Result: **LOSE** — reconstruction served more correct
  conclusions; precomputation's measured advantages were lower
  reconstruction effort (proxy) and guaranteed contradiction
  visibility. The degradation module is experimental and does not
  change certified serving.
- Test-driven development discipline in `CONTRIBUTING.md`: Ontos
  adopts the Cheddar Verification invariants INV-060–062 by reference
  and hash (per cheddar_framework ADR-002) — behaviour changes start
  from a failing test; changes to term certification, the
  deterministic query paths, or provenance output require a test that
  fails without the change; pull requests show the red → green
  transition.

## [0.1.0] - 2026-11-05

The first release: slice 1 (the sample demo loop) plus slice 2, the APEX
benchmark record as the first real dataset.

### Added

- **Slice 1 — the demo loop.** `ontos sample` builds a bundled fictional
  exercise-platform database (organizations, exercises, runs, events,
  findings); `ontos generate` drafts an ontology from its schema with no
  model credentials (deterministic template definitions; optional
  LLM-enriched drafts when an OpenAI-compatible endpoint is configured,
  labeled `origin=llm`); `ontos certify` reviews drafts interactively or
  scripted, recording who certified each term and when; `ontos ask`
  answers a small set of deterministic question shapes (counts,
  recurrence, per-organization rollups, severity breakdown, run
  timelines) from certified terms only, returning the SQL and term-level
  certification provenance with every answer.
- **The certification gate.** Draft, rejected, or absent terms are never
  served. A question that needs an uncertified term is refused, and the
  refusal names the term and its state. There is no bypass flag. Editing
  a certified term's definition returns it to draft.
- **MCP server.** `ontos mcp-serve` exposes `ask`, `get_term`, and
  `list_terms` over stdio through the official MCP Python SDK — the same
  service paths, gate, and provenance as the CLI.
- **Postgres metadata ingest** for `generate` (with an installed driver);
  serving remains SQLite in this release.
- **Slice 2 — APEX as the first real dataset.** `ontos apex-sample`
  builds a database from the APEX escape-claim benchmark record bundled
  in the repo (84 claim runs, 336 probe cells across 21 models and two
  probe families, recorded 2026-11-03 to 2026-11-05); `ontos demo-apex`
  runs the full generate → certify → ask loop over it. The verdict
  vocabulary carries precise certified definitions (`verdict.held`,
  `verdict.falsified`, `verdict.incomplete`, `verdict.inconclusive`),
  and three questions are served deterministically: which models hold at
  every seed tested, every escape on a named probe, and one named
  model's full run history across families — the last also answered
  through the MCP server in the demo.
- Contributor surface: `CONTRIBUTING.md`, issue and pull request
  templates.
- Distribution name: the project's PyPI distribution name is
  `apex-ontos` (the APEX family brand), while the project, repository,
  import package, and CLI command remain Ontos / `ontos`. This release
  is GitHub-only; no PyPI upload has been made.
- Automated tests covering generation, the certification gate (including
  negative controls), answers and provenance, the MCP round trip, and the
  APEX dataset path.

[Unreleased]: https://github.com/dmaynor/ontos/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/dmaynor/ontos/releases/tag/v0.1.0
