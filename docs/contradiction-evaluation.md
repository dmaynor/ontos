# Contradiction evaluation: learning from conflict history

The contradiction-visibility build (see `contested-terms.md`) made
conflicts a first-class, recorded, append-only part of the store, in
structured evaluable form. This page describes the evaluation pass
built on that history — David's follow-on, 2026-12-07: *"if we can
evaluate previous contradictions it might help identify additional
or use as training data not to make same mistake."*

The pass has two workstreams. Both are **read-only** and
**proposal-side**. Serving stays deterministic, no model is consulted
anywhere in this pass, and nothing the pass produces becomes
certified, contested, or served without human certification — the
same gate as every other proposal in Ontos.

## Workstream 1: identify additional contradictions

History is clustered by **shape**: source binding (kind + table +
column), source table (kind + table), conflict category,
proposer-origin pair, and certifier pair. A shape is *recurring* at
two or more entries.

The current certified term set is then swept, deterministically, for
two candidate types — and only these:

- **`unrecorded-conflict`** — a pair of certified terms that strictly
  conflicts under the definition in `contested-terms.md`, but is not
  recorded as an open conflict, and whose binding shape (or, failing
  that, table shape) appears in history. This is the shape of a store
  whose terms were certified before conflict recording existed, or of
  a conflict no ask ever depended on, so no detection point ever
  fired for it.
- **`duplicate-on-collision-prone-binding`** — two certified terms
  stating *identical* content on a binding whose shape is recurring
  in history. A duplicate is not a conflict today; it is how the next
  one gets planted, because the two names diverge the first time one
  of them is edited.

Every candidate cites the history entries that motivated it
(`motivated_by`: conflict ids). A pair with **no** history shape
behind it is not flagged, even if it strictly conflicts: finding
brand-new conflicts is the detection layer's job (certify time and
ask time), and this pass does not duplicate it.

Candidates are **flagged for a human only**. The sweep performs no
store writes: it does not call the recording paths, does not make a
term contested, and does not change any served answer. If a human
agrees with a candidate, the path to contesting it is the ordinary
one — the conflict is recorded when a detection point next fires
(certify or ask), or the human resolves it directly.

Surfaces: `service.evaluate_conflicts`, the MCP `evaluate_conflicts`
tool, and `ontos evaluate [--json]`.

## Workstream 2: the guidance corpus

`service.export_guidance_corpus`, the MCP `export_guidance_corpus`
tool, and `ontos corpus [--out FILE] [--synthetic-id ID ...]` export
the corpus (format `ontos-contradiction-corpus/1`). Every entry is
copied field-by-field from the stored history's `evaluation` record:
both sides (ids, names, definitions, source mappings, proposer
origins, certifiers), category, binding, detection point and time,
surfaces contested, and — for resolved conflicts — the resolution.

The outcome is **parsed from the recorded resolution action**, which
names the side the human acted on (`term rejected ('NAME', by
ACTOR)`): that side is the entry's `losing_side`, the other its
`surviving_side`. When a conflict is open, or an action names neither
side, both fields are null — the outcome is never invented.

Consumers, both proposal-side:

- **generate / enrich guidance** — the resolved, non-synthetic
  entries are the corpus's `guidance_examples`: negative examples of
  definition pairs that collided, with the resolution, in a stable
  JSON format an enrichment prompt (or a human writing definitions)
  can consume. This lane delivers the export and this documented
  integration point; it does not rewire `enrich`'s prompt contract,
  which is per-term and needs its own test-first change.
- **certify pre-check** — wired in this lane. Before a certification
  is recorded (scripted and interactive CLI paths, and
  `service.certify_precheck`), the term is checked against history:
  a `collision-shape` warning shows the historical example when the
  term claims a binding where certified terms collided before, and a
  `resurrected-definition` warning fires when the term's definition
  is the text that *lost* a resolved conflict on that binding. The
  pre-check is a warning, never a block, and it writes nothing.

**Synthetic entries.** Planted/test conflicts are never training
data presented as real. A caller that knows which history entries
are planted declares their ids (`synthetic_ids` /
`--synthetic-id`); those entries are marked `synthetic: true`,
listed under `excluded_synthetic`, and kept out of
`guidance_examples`.

## Cold start, stated plainly

The corpus starts empty and grows only as real contradictions are
recorded and resolved. With no resolved, non-synthetic entries, the
corpus status is **`insufficient-history`** — for guidance purposes
the pass has nothing to teach yet, and it says so instead of
manufacturing history.

That is the state of both shipped demo stores today (verified
2026-12-07): the slice-1 demo store and the APEX demo store each
contain **zero recorded conflicts**, so `ontos evaluate` on either
reports no clusters, no candidates, and a corpus status of
`insufficient-history`. The machinery is proven on planted stores in
`tests/test_evaluate.py` (planted collision shapes are found, planted
non-collisions are not flagged, the export is verified field-by-field
against stored history); the production corpus is empty, and the
first real guidance value arrives with the first real resolved
contradiction.

The Dec 2 lessons-terms DISPUTED entries were **not** used as a
seed: whether they seed the corpus remains David's open call, and
this pass does not pre-empt it.

## Relationship to the rest of Ontos

`src/ontos/evaluate.py` consumes the `evaluation` records from
`src/ontos/conflicts.py` / the store's conflict history and the
store's certified terms; it imports the conflict *definition* from
`ontos.conflicts` rather than restating it, so the sweep can never
drift from what serving treats as a conflict. `src/ontos/degrade.py`
(the FALLSCRIPT experiment) is unrelated and remains off the serving
path; this pass is not a degradation mechanism — it changes no
conclusion, it flags candidates and exports history.
