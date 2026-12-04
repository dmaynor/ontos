# Contributing to Ontos

Thanks for stopping by. Ontos is a certification-first auto-ontology
layer for agents: an LLM (or a deterministic template) *proposes* term
definitions, a human *certifies* them, and the serving path answers
questions deterministically from certified terms only — it never calls a
model, and an uncertified term is never served.

Contributions are welcome. Issues and pull requests are the front door;
there is no other gate.

## Run the demo

Requirements: Python 3.11 or newer (3.12 is tested in CI).

```sh
git clone https://github.com/dmaynor/ontos.git
cd ontos
python3 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/ontos demo
```

The demo scrubs model credentials on purpose and runs the whole loop in a
fresh `demo-workspace/`: build the bundled sample database, generate a
draft ontology, watch the gate refuse a question, certify a named subset
of terms, answer questions with SQL and provenance, and answer the same
question again through a real MCP client call. It ends with
`DEMO COMPLETE`.

The APEX dataset demo (the first real dataset: the APEX escape-claim
benchmark record) runs the same loop over real data:

```sh
.venv/bin/ontos demo-apex
```

## Run the tests

```sh
.venv/bin/pip install -e .[dev]
.venv/bin/python -m pytest
```

CI runs the test suite and both demos on pushes and pull requests. A
change that breaks the demo or the gate has not landed until both are
green again.

## Test-driven development

Ontos is governed as a Cheddar programme (see ADR-002 in
[dmaynor/cheddar_framework](https://github.com/dmaynor/cheddar_framework)),
and its test discipline has a single home there: the Verification
invariants **INV-060–062** in that repo's `docs/invariants.md` —
INV-060, test-first for behaviour changes; INV-061, completion claims
cite red → green evidence; INV-062, a test that cannot fail is not
evidence. The invariants are incorporated here by reference and hash —
the same cross-reference discipline Ontos applies to certified terms —
not copied, so the text cannot drift between the two repos:

- Governing text: `docs/invariants.md` (INV-060–062), cheddar_framework
  commit `105854533ffe6cca58dc2384c94a32471df0868e`, file SHA-256
  `a44889ea3ed0277744236f220fa88833f667c3aefc2507d0145d92be73959419`
- Governance record: `docs/adr/ADR-002-ontos-governed-as-cheddar-programme.md`,
  cheddar_framework commit `c30b2a05dc47623be9a8914de2545636c86cd48e`,
  file SHA-256
  `14761d5e31341abe335b92634ab569bad3fad6f21b03700dc05dd7bd71ffe873`

Discipline changes are made once, in Cheddar, and propagate by
re-citation. A stale citation above is a defect of the same class as a
stale certified-terms hash.

How the invariants land in this repo:

- **Failing test before code (INV-060).** A behaviour change starts as
  a test that fails for the right reason: the behaviour is absent or
  wrong. Then the smallest change that turns it green. If you cannot
  write the failing test, you do not yet understand the change well
  enough to make it.
- **Certification and serving changes carry the strictest form.**
  Deterministic serving and provenance are this project's core claims.
  A change to term certification (state transitions, certifier
  provenance, edit-returns-to-draft), to the deterministic query paths
  (`ask`, the APEX ask shapes, SQL generation), or to provenance
  output requires a test that fails without the change. Without that
  prior red, the change does not land — however obvious the fix looks.
- **Show the red → green transition (INV-061).** A pull request
  description states what the new or changed test did before the
  change — the failure it produced — and after. A green suite that
  never went red is not evidence: it proves the tests pass, not that
  they can fail.
- **A test that cannot exercise its data says so loudly (INV-062).**
  If a test cannot reach the fixture, dataset, or state it exists to
  check, it says so in its output — it never passes silently over the
  gap. A quietly skipped check is worse than no check, because it
  reads as coverage.
- **Negative controls are the standing example.** The gate tests
  already work this way: an uncertified term must be refused, by name.
  New gate-adjacent behaviour gets the same treatment — a test that
  would catch the bypass, written before the path it guards exists.

## The one rule that is not negotiable

The certification gate is the product. There is no flag, environment
variable, or code path that serves an uncertified term, and a pull request
that adds one will not be merged. Tests include negative controls for
exactly this — an uncertified term must be refused, with the refusal
naming the term and its state. If your change touches `ask`, `service`,
or `store`, expect the review to start there.

## Propose a term definition change

Term definitions are data, not code: they live in the ontology store and
are drafted by `ontos generate`. To propose a better definition:

1. Open an issue using the feature-request template (or a plain issue)
   naming the term, the dataset it belongs to, the current definition,
   and your proposed text.
2. Say *why*: what question does the current definition answer wrong, or
   what does it leave ambiguous? Definitions are certified on their
   precision, not their length.
3. If the term is one of the APEX verdict terms (`verdict.held`,
   `verdict.falsified`, `verdict.incomplete`, `verdict.inconclusive`),
   the bar is higher: those definitions are the benchmark's claim
   semantics, and a change needs to state what happens to runs already
   recorded under the old definition.

Editing a certified term's definition returns it to draft in the store —
that behaviour is deliberate and is not a bug.

## Pull request expectations

- Keep the change scoped; unrelated refactors ride in their own PR.
- Behaviour changes arrive test-first (see "Test-driven development"
  above): the failing test lands with — or before — the change it
  covers, and the PR description shows the red → green transition.
  Gate changes need a negative control (a test that an uncertified
  term is refused).
- Run the demo (`ontos demo`, and `ontos demo-apex` if you touched the
  APEX dataset) and the full test suite before opening the PR, and say so
  in the PR description.
- Update `CHANGELOG.md` under `Unreleased` for anything a user would
  notice.
- Docs must not claim what the code does not do. Ontos marks design
  intent as design intent everywhere; keep that discipline.

## License

By contributing, you agree your contributions are licensed under the
Apache License 2.0 (see [LICENSE](LICENSE)).
