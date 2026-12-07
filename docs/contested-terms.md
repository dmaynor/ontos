# Contested terms: contradiction visibility in serving

Ontos's pitch is provenance: every answer carries the certified terms
it used. That pitch fails silently if two certified terms contradict
each other and an answer depending on them comes back looking clean.
The FALLSCRIPT experiment (see `fallscript-ontos-test.md`) measured
exactly that: baseline serving surfaced a contradiction in 0 of 17
served conclusions. This page describes the shipped fix: contradictions
between certified terms are detected, recorded, and returned as a
first-class **contested** state on every serving surface.

## What "conflict" means

The narrowest definition the store's schema supports, implemented in
`src/ontos/conflicts.py`. Two **distinct certified** terms conflict when
all of these hold:

1. they have the same `kind`;
2. they claim the same source binding — the same `source_table` and
   `source_column`; and
3. their certified content is incompatible: the definition text
   differs, or (for relationships) the `related_term` target differs.

The category is recorded with the conflict: `definition-mismatch` or
`target-mismatch`.

Exclusions, which matter as much as the rule:

- **Different kinds are complementary, not competing.** `generate`
  emits both an attribute (`finding.run_id`) and a relationship
  (`finding.in_run`) for one foreign-key column; they describe the
  same column in different roles.
- **Terms with no source binding** (`source_table` is None) make no
  source claim, so there is nothing mechanical to contradict.
- **Vocabulary value terms** — kind `entity` carrying a
  `source_column`, e.g. `verdict.held` / `verdict.falsified` — are
  excluded: each defines a distinct enumerated *value* of a column,
  not the concept the column represents, and the store does not record
  which value a term defines, so value terms cannot be told apart from
  competing concept definitions by any mechanical rule. Schema-generated
  entity terms always have `source_column` None, so this exclusion
  costs the rule nothing on generated terms.
- **Identical definition and target** under the same binding is a
  duplicate statement of the same meaning, not an incompatibility.

Drafts cannot contest anything: conflict is a property of certified
content. Detection is deterministic; no model is consulted anywhere in
detection or serving.

## Detection: two points

- **Certification time.** Certifying a term checks it against every
  other certified term. If it conflicts, the conflict is recorded and
  the certify output shows it at the decision point — both definitions,
  both certifiers — before the human moves on. Certification is *not*
  blocked: a human may need to certify the challenger in order to
  resolve the conflict. The contested state takes effect immediately.
- **Ask time.** Every answer checks the terms it depends on. A store
  whose terms were certified before conflict recording existed is
  caught here on first ask; a conflict first seen at ask time is
  recorded with `detection_point = "ask"`.

## The contested result

An answer that depends on a contested term returns, on **every**
surface (service layer, CLI, MCP — they share the service path):

```json
{
  "status": "contested",
  "answer": "Contested: this question depends on certified term(s) ...",
  "rows": [],
  "sql": null,
  "terms_used": [],
  "contested_terms": [
    {"name": "finding.severity",
     "conflicts": [{"id": 1, "status": "open",
                    "terms": [ {both sides' full records} ],
                    "category": "definition-mismatch",
                    "detected_at": "...", "detection_point": "certify",
                    "surfaces_contested": ["service"]}]}
  ]
}
```

Both sides are carried in full: definition, source mapping, and
certification provenance (who certified each side, and when). Nothing
is served — no rows, no SQL, neither side silently picked. The CLI
`ask` exit code for a contested result is 3, the refusal code; the
result's `status` field distinguishes `"contested"` from `"refused"`.
Term lookups (`get_term`, `list_terms`, and the MCP equivalents) also
carry a term's open conflicts (`conflicts`, `contested: true`) — a
lookup never presents a contested certified term as clean either.

## Resolution

A conflict clears only by a human changing one side through the
existing certify machinery:

- **reject** one side (`ontos certify --reject NAME`), or
- **edit** one side (`ontos certify --edit NAME DEFINITION` — editing
  a certified term returns it to draft, which already ends the
  certified-vs-certified conflict) and re-certify it in a form that no
  longer conflicts.

There is no auto-resolution, no expiry, and no serving flag that
bypasses the contested state. After resolution, normal serving is
restored immediately.

## Contradiction history: retained, append-only, evaluable

Resolution does **not** erase the contradiction (David, 2026-12-07:
"It needs to be kept for historical purposes as well."). When a
conflict is resolved, its row transitions to a resolved state and is
retained permanently:

- both sides are **snapshotted at detection time** (full term record:
  definition, source mapping, proposer origin, certification
  provenance), so a later edit cannot rewrite what the contradiction
  was;
- the record carries when it was detected and at which detection point
  (certify vs ask), **which surfaces it contested** (`service` /
  `cli` / `mcp`, recorded each time a surface returns it as contested),
  and the resolution: the action the certify flow captured (e.g.
  "term rejected ('x', by y)"), who resolved it, and when. The certify
  flow captures no free-text rationale beyond action and actor, and
  the record carries exactly what was captured — nothing invented;
- a second, later conflict on the same term creates a **second**
  history entry; history is never overwritten.

Current state and history are distinct in the data and on every
surface, the same archival-vs-endorsement separation the FALLSCRIPT
experiment used: a term's record shows `conflicts` (open — contests
serving now) separately from `conflict_history` (resolved — history
only, contests nothing). A resolved contradiction never makes a term
serve as contested. There is **no deletion path** for conflict
history: no store, service, CLI, or MCP operation deletes conflict
rows, and resolution routes through state changes on terms, never
through removing the record.

### Evaluable form, and the boundary on its use

History is stored in structured, machine-evaluable form, not only as
display text. Every conflict record exposes a flat `evaluation`
record — both terms' ids, names, definitions, source mappings,
proposer origins (`llm` / `template` / `human`), certifiers and
certification timestamps, the conflict category, detection point and
timestamp, surfaces contested, and the resolution — readable through
the service layer (`service.list_conflict_history`) and the MCP read
surface (`list_conflict_history` tool), so a later evaluation pass can
consume it without scraping CLI text or the SQLite file.

Intended uses of that history, now built as the evaluation pass
(see `contradiction-evaluation.md` — no model calls ship with it
either):

- identifying further contradictions: clusters of past conflicts by
  shape motivate a deterministic sweep of the current certified set,
  whose candidate conflicts are flagged to a human — never contested
  by the pattern match itself;
- training/guidance data for the **proposal** step: past mistakes are
  exported as a corpus of negative examples, and a certify pre-check
  warns when a term being certified repeats a recorded collision
  shape or a definition that already lost a conflict.

The boundary is strict: history informs the proposal side only.
Serving stays deterministic, and no evaluation output becomes a
certified term or a serving change without human certification —
the same gate as every other proposal in Ontos.

## Storage and migration

Conflicts live in a `conflicts` table in the ontology store. Both
sides' snapshots and the evaluation fields are columns on that table
(snapshots as JSON of the term record at detection). The store has no
migration framework; its convention is idempotent schema creation on
open. The `conflicts` table is created that way, and stores whose
table predates the history columns get them added in place by an
additive `ALTER TABLE` on open — existing rows are preserved.

## Relationship to the FALLSCRIPT experiment

`src/ontos/degrade.py` is **not** reused here, deliberately. It is the
experiment's in-memory representation — authored fallbacks over
hypothetical evidence losses, with no store, no certification state,
and no resolution machinery. Serving needed the store's actual
certified terms, persistent records, and human resolution, so
contradiction visibility is implemented against the store directly
(`src/ontos/conflicts.py` + the store's conflict record). degrade.py
stays experimental and off the serving path; the one idea carried over
is its status vocabulary's core distinction — a contradiction must
remain visible in the result, never degraded away.
