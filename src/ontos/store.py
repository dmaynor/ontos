"""The ontology store: terms, their states, and their certification records.

The store is a single SQLite file. It is the product's memory: a term exists
as a *draft* until a human certifies it, and only certified terms may be
served. Certification is recorded with who certified the term and when -
that record is the provenance every answer carries.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from ontos import conflicts as _conflict_detection

STATES = ("draft", "certified", "rejected")
KINDS = ("entity", "attribute", "relationship")
ORIGINS = ("template", "llm", "human")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Term:
    name: str
    kind: str  # entity | attribute | relationship
    definition: str
    origin: str = "template"  # template | llm | human
    state: str = "draft"  # draft | certified | rejected
    source_table: str | None = None
    source_column: str | None = None
    related_term: str | None = None  # for relationships: target entity term
    certified_by: str | None = None
    certified_at: str | None = None
    decided_by: str | None = None  # who rejected (or last decided) the term
    decided_at: str | None = None
    id: int | None = None
    created_at: str = ""
    updated_at: str = ""

    def provenance(self) -> dict:
        """The certification record an answer carries for this term."""
        return {
            "name": self.name,
            "kind": self.kind,
            "certified_by": self.certified_by,
            "certified_at": self.certified_at,
        }

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "kind": self.kind,
            "definition": self.definition,
            "origin": self.origin,
            "state": self.state,
            "source_table": self.source_table,
            "source_column": self.source_column,
            "related_term": self.related_term,
            "certified_by": self.certified_by,
            "certified_at": self.certified_at,
            "decided_by": self.decided_by,
            "decided_at": self.decided_at,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


_SCHEMA = """
CREATE TABLE IF NOT EXISTS terms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL,
    definition TEXT NOT NULL,
    origin TEXT NOT NULL DEFAULT 'template',
    state TEXT NOT NULL DEFAULT 'draft',
    source_table TEXT,
    source_column TEXT,
    related_term TEXT,
    certified_by TEXT,
    certified_at TEXT,
    decided_by TEXT,
    decided_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS conflicts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    term_a TEXT NOT NULL,
    term_b TEXT NOT NULL,
    kind TEXT NOT NULL,
    binding_table TEXT,
    binding_column TEXT,
    detail TEXT NOT NULL,
    detected_at TEXT NOT NULL,
    detected_by TEXT,
    term_a_snapshot TEXT,
    term_b_snapshot TEXT,
    surfaces_contested TEXT NOT NULL DEFAULT '[]',
    category TEXT,
    detection_point TEXT,
    resolved_at TEXT,
    resolved_by TEXT,
    resolution TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS conflicts_open_pair
    ON conflicts(term_a, term_b) WHERE resolved_at IS NULL;
"""


@dataclass
class Conflict:
    """A recorded contradiction between two certified terms.

    A conflict is data, not a log line: it is written to the store when
    detected (at certification time, or at ask time for stores whose
    terms were certified before detection existed), it persists across
    opens, and it clears only when a human resolution changes one side
    (reject, or edit + recertify) so the pair no longer conflicts.

    HISTORY (David, 2026-12-07): resolution never erases the record.
    The row transitions to a resolved state and is retained permanently
    as history. Both sides are SNAPSHOTTED at detection time (full term
    record: definition, source mapping, certification provenance), so
    a later edit or rejection of one side cannot rewrite what the
    contradiction was. The record also carries which surfaces it
    contested (service / cli / mcp), how and by whom it was resolved,
    and when. There is no deletion path for conflict rows anywhere in
    the store, the service layer, the CLI, or the MCP server.
    """

    id: int | None
    term_a: str
    term_b: str
    kind: str
    binding_table: str | None
    binding_column: str | None
    detail: str
    detected_at: str
    detected_by: str | None = None
    term_a_snapshot: str | None = None  # JSON of term_a's record at detection
    term_b_snapshot: str | None = None  # JSON of term_b's record at detection
    surfaces_contested: str = "[]"  # JSON list: "service" | "cli" | "mcp"
    category: str | None = None  # definition-mismatch | target-mismatch
    detection_point: str | None = None  # certify | ask | detect
    resolved_at: str | None = None
    resolved_by: str | None = None
    resolution: str | None = None

    def involves(self, name: str) -> bool:
        return name in (self.term_a, self.term_b)

    @property
    def is_resolved(self) -> bool:
        return self.resolved_at is not None

    def _side(self, store: "Store", name: str, snapshot: str | None) -> dict:
        if snapshot:
            try:
                return json.loads(snapshot)
            except ValueError:
                pass
        term = store.get_term(name)
        return term.to_dict() if term else {"name": name, "state": "absent"}

    def to_dict(self, store: "Store") -> dict:
        """The conflict as recorded: BOTH sides as they stood at
        detection (definition, source mapping, certification
        provenance - from the detection-time snapshots, so history
        cannot be rewritten by later edits), plus the resolution
        record when resolved. `status` keeps history distinct from
        current state: "open" contests serving now; "resolved" is
        history only and contests nothing."""
        return {
            "id": self.id,
            "status": "resolved" if self.is_resolved else "open",
            "terms": [
                self._side(store, self.term_a, self.term_a_snapshot),
                self._side(store, self.term_b, self.term_b_snapshot),
            ],
            "kind": self.kind,
            "binding": {
                "source_table": self.binding_table,
                "source_column": self.binding_column,
            },
            "detail": self.detail,
            "category": self.category,
            "detected_at": self.detected_at,
            "detected_by": self.detected_by,
            "detection_point": self.detection_point,
            "surfaces_contested": json.loads(self.surfaces_contested or "[]"),
            "resolved_at": self.resolved_at,
            "resolved_by": self.resolved_by,
            "resolution": self.resolution,
            "evaluation": self.evaluation_record(store),
        }

    def evaluation_record(self, store: "Store") -> dict:
        """The flat, structured, machine-evaluable form of this
        conflict - the record a later evaluation pass clusters and
        learns from without scraping display text or the DB file.
        Every field is populated from the detection-time snapshots and
        the resolution record, as far as the store's data supports:
        both terms' ids/names/definitions/source mappings/proposer
        origins/certifiers, the conflict category, when and at which
        detection point it was found, which surfaces it contested, and
        the resolution (action, resolver, timestamp) when resolved.
        The certify flow captures no free-text rationale beyond the
        recorded action and actor; `resolution.action` carries exactly
        what it captured, nothing invented."""
        def side(name, snapshot):
            record = self._side(store, name, snapshot)
            return {
                "id": record.get("id"),
                "name": record.get("name"),
                "kind": record.get("kind"),
                "definition": record.get("definition"),
                "origin": record.get("origin"),  # proposer: llm | template | human
                "source_table": record.get("source_table"),
                "source_column": record.get("source_column"),
                "related_term": record.get("related_term"),
                "certified_by": record.get("certified_by"),
                "certified_at": record.get("certified_at"),
            }

        return {
            "conflict_id": self.id,
            "status": "resolved" if self.is_resolved else "open",
            "category": self.category,
            "kind": self.kind,
            "binding": {
                "source_table": self.binding_table,
                "source_column": self.binding_column,
            },
            "term_a": side(self.term_a, self.term_a_snapshot),
            "term_b": side(self.term_b, self.term_b_snapshot),
            "detected_at": self.detected_at,
            "detection_point": self.detection_point,
            "detected_by": self.detected_by,
            "surfaces_contested": json.loads(self.surfaces_contested or "[]"),
            "resolution": (
                {
                    "action": self.resolution,
                    "resolved_by": self.resolved_by,
                    "resolved_at": self.resolved_at,
                }
                if self.is_resolved
                else None
            ),
        }


class Store:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(_SCHEMA)
        self._migrate_conflicts_columns()
        self.conn.commit()

    def _migrate_conflicts_columns(self) -> None:
        """Additive migration for the conflicts table, following this
        store's existing convention (idempotent CREATE IF NOT EXISTS
        schema on open; there is no migration framework in the repo).
        Stores whose conflicts table predates the history columns get
        them added in place; existing rows are preserved."""
        cols = {r["name"] for r in self.conn.execute("PRAGMA table_info(conflicts)")}
        for column, ddl in (
            ("term_a_snapshot", "TEXT"),
            ("term_b_snapshot", "TEXT"),
            ("surfaces_contested", "TEXT NOT NULL DEFAULT '[]'"),
            ("category", "TEXT"),
            ("detection_point", "TEXT"),
        ):
            if column not in cols:
                self.conn.execute(f"ALTER TABLE conflicts ADD COLUMN {column} {ddl}")

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # -- meta ------------------------------------------------------------
    def set_meta(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO meta(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self.conn.commit()

    def get_meta(self, key: str, default: str | None = None) -> str | None:
        row = self.conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    # -- terms -----------------------------------------------------------
    def upsert_term(self, term: Term) -> Term:
        """Insert a generated term, or refresh it if it is still a draft.

        Certified and rejected terms are never clobbered by regeneration:
        a human decision outranks a fresh proposal.
        """
        existing = self.get_term(term.name)
        ts = now_iso()
        if existing is None:
            cur = self.conn.execute(
                "INSERT INTO terms(name, kind, definition, origin, state, "
                "source_table, source_column, related_term, created_at, updated_at) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    term.name,
                    term.kind,
                    term.definition,
                    term.origin,
                    term.state,
                    term.source_table,
                    term.source_column,
                    term.related_term,
                    ts,
                    ts,
                ),
            )
            self.conn.commit()
            term.id = cur.lastrowid
            term.created_at = ts
            term.updated_at = ts
            return term
        if existing.state == "draft":
            self.conn.execute(
                "UPDATE terms SET definition = ?, origin = ?, kind = ?, "
                "source_table = ?, source_column = ?, related_term = ?, updated_at = ? "
                "WHERE name = ?",
                (
                    term.definition,
                    term.origin,
                    term.kind,
                    term.source_table,
                    term.source_column,
                    term.related_term,
                    ts,
                    term.name,
                ),
            )
            self.conn.commit()
            return self.get_term(term.name)  # type: ignore[return-value]
        return existing

    def _row_to_term(self, row: sqlite3.Row) -> Term:
        return Term(
            id=row["id"],
            name=row["name"],
            kind=row["kind"],
            definition=row["definition"],
            origin=row["origin"],
            state=row["state"],
            source_table=row["source_table"],
            source_column=row["source_column"],
            related_term=row["related_term"],
            certified_by=row["certified_by"],
            certified_at=row["certified_at"],
            decided_by=row["decided_by"],
            decided_at=row["decided_at"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def get_term(self, name: str) -> Term | None:
        row = self.conn.execute("SELECT * FROM terms WHERE name = ?", (name,)).fetchone()
        return self._row_to_term(row) if row else None

    def list_terms(self, state: str | None = None, kind: str | None = None) -> list[Term]:
        sql = "SELECT * FROM terms"
        clauses, params = [], []
        if state:
            clauses.append("state = ?")
            params.append(state)
        if kind:
            clauses.append("kind = ?")
            params.append(kind)
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY kind, name"
        return [self._row_to_term(r) for r in self.conn.execute(sql, params)]

    def certify(self, name: str, by: str) -> Term:
        term = self._require(name)
        ts = now_iso()
        self.conn.execute(
            "UPDATE terms SET state = 'certified', certified_by = ?, certified_at = ?, "
            "decided_by = ?, decided_at = ?, updated_at = ? WHERE name = ?",
            (by, ts, by, ts, ts, name),
        )
        self.conn.commit()
        # Certification is a detection point: if the newly certified
        # term conflicts with an already-certified term, the conflict
        # is recorded now (the certify surfaces show it to the human).
        self.record_conflicts_for(name, by)
        return self.get_term(name)  # type: ignore[return-value]

    def reject(self, name: str, by: str) -> Term:
        term = self._require(name)
        ts = now_iso()
        self.conn.execute(
            "UPDATE terms SET state = 'rejected', decided_by = ?, decided_at = ?, "
            "updated_at = ? WHERE name = ?",
            (by, ts, ts, name),
        )
        self.conn.commit()
        # Rejecting one side is a human resolution: any conflict it was
        # part of no longer has two certified sides.
        self._resolve_stale_conflicts(name, by, "term rejected")
        return self.get_term(name)  # type: ignore[return-value]

    def edit_definition(self, name: str, definition: str, by: str) -> Term:
        """Edit a term's definition.

        Editing a *certified* term returns it to draft: the certified text
        is what was approved, so changed text must be certified again.
        """
        term = self._require(name)
        ts = now_iso()
        if term.state == "certified":
            self.conn.execute(
                "UPDATE terms SET definition = ?, origin = 'human', state = 'draft', "
                "certified_by = NULL, certified_at = NULL, updated_at = ? WHERE name = ?",
                (definition, ts, name),
            )
        else:
            self.conn.execute(
                "UPDATE terms SET definition = ?, origin = 'human', updated_at = ? "
                "WHERE name = ?",
                (definition, ts, name),
            )
        self.conn.commit()
        # Editing a certified term returns it to draft, so it can no
        # longer be one side of a certified-vs-certified conflict.
        self._resolve_stale_conflicts(name, by, "term edited")
        return self.get_term(name)  # type: ignore[return-value]

    # -- conflicts -----------------------------------------------------
    def _row_to_conflict(self, row: sqlite3.Row) -> Conflict:
        return Conflict(
            id=row["id"],
            term_a=row["term_a"],
            term_b=row["term_b"],
            kind=row["kind"],
            binding_table=row["binding_table"],
            binding_column=row["binding_column"],
            detail=row["detail"],
            detected_at=row["detected_at"],
            detected_by=row["detected_by"],
            term_a_snapshot=row["term_a_snapshot"],
            term_b_snapshot=row["term_b_snapshot"],
            surfaces_contested=row["surfaces_contested"] or "[]",
            category=row["category"],
            detection_point=row["detection_point"],
            resolved_at=row["resolved_at"],
            resolved_by=row["resolved_by"],
            resolution=row["resolution"],
        )

    def list_conflicts(self, include_resolved: bool = False) -> list[Conflict]:
        sql = "SELECT * FROM conflicts"
        if not include_resolved:
            sql += " WHERE resolved_at IS NULL"
        sql += " ORDER BY id"
        return [self._row_to_conflict(r) for r in self.conn.execute(sql)]

    def unresolved_conflicts_for(self, name: str) -> list[Conflict]:
        return [c for c in self.list_conflicts() if c.involves(name)]

    def conflict_history_for(self, name: str) -> list[Conflict]:
        """Resolved conflicts involving `name`, oldest first - the
        term's contradiction HISTORY. History is append-only: entries
        are never updated after resolution and never deleted."""
        return [
            c for c in self.list_conflicts(include_resolved=True)
            if c.involves(name) and c.is_resolved
        ]

    def note_contested_surface(self, conflict_id: int, surface: str) -> None:
        """Record that `surface` ("service" | "cli" | "mcp") returned
        this conflict as a contested result, so the history shows
        where the contradiction actually bit."""
        row = self.conn.execute(
            "SELECT surfaces_contested FROM conflicts WHERE id = ?", (conflict_id,)
        ).fetchone()
        if row is None:
            return
        surfaces = json.loads(row["surfaces_contested"] or "[]")
        if surface not in surfaces:
            surfaces.append(surface)
            self.conn.execute(
                "UPDATE conflicts SET surfaces_contested = ? WHERE id = ?",
                (json.dumps(surfaces), conflict_id),
            )
            self.conn.commit()

    def _record_conflict(
        self, a: Term, b: Term, detail: str, by: str | None,
        detection_point: str = "certify",
    ) -> Conflict:
        first, second = sorted((a, b), key=lambda t: t.name)
        for existing in self.list_conflicts():
            if (existing.term_a, existing.term_b) == (first.name, second.name):
                return existing
        key = _conflict_detection.binding_key(first)
        cur = self.conn.execute(
            "INSERT INTO conflicts(term_a, term_b, kind, binding_table, "
            "binding_column, detail, detected_at, detected_by, "
            "term_a_snapshot, term_b_snapshot, surfaces_contested, "
            "category, detection_point) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '[]', ?, ?)",
            (
                first.name, second.name, first.kind,
                key[0] if key else None, key[1] if key else None,
                detail, now_iso(), by,
                json.dumps(first.to_dict()), json.dumps(second.to_dict()),
                _conflict_detection.conflict_category(first, second),
                detection_point,
            ),
        )
        self.conn.commit()
        row = self.conn.execute(
            "SELECT * FROM conflicts WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return self._row_to_conflict(row)

    def record_conflicts_for(
        self, name: str, by: str | None, detection_point: str = "certify"
    ) -> list[Conflict]:
        """Detect conflicts between the certified term `name` and every
        other certified term, recording any not yet recorded. Returns
        the unresolved conflicts involving `name`."""
        term = self.get_term(name)
        if term is None or term.state != "certified":
            return []
        for other in self.list_terms(state="certified"):
            detail = _conflict_detection.conflict_detail(term, other)
            if detail is not None:
                self._record_conflict(term, other, detail, by, detection_point)
        return self.unresolved_conflicts_for(name)

    def detect_conflicts(self, by: str | None = None) -> list[Conflict]:
        """Sweep every certified pair, recording conflicts not yet
        recorded (e.g. in a store whose terms were certified before
        detection existed). Returns all unresolved conflicts."""
        for a, b, detail in _conflict_detection.find_conflicts(self.list_terms()):
            self._record_conflict(a, b, detail, by, detection_point="detect")
        return self.list_conflicts()

    def _resolve_stale_conflicts(self, name: str, by: str, action: str) -> None:
        """After a human changes one side, any recorded conflict whose
        pair no longer conflicts is marked resolved - never deleted.
        Conflicts whose pair still conflicts stay open."""
        for conflict in self.unresolved_conflicts_for(name):
            a = self.get_term(conflict.term_a)
            b = self.get_term(conflict.term_b)
            still = (
                a is not None and b is not None
                and a.state == "certified" and b.state == "certified"
                and _conflict_detection.conflict_detail(a, b) is not None
            )
            if not still:
                self.conn.execute(
                    "UPDATE conflicts SET resolved_at = ?, resolved_by = ?, "
                    "resolution = ? WHERE id = ?",
                    (now_iso(), by, f"{action} ('{name}', by {by})", conflict.id),
                )
        self.conn.commit()

    def _require(self, name: str) -> Term:
        term = self.get_term(name)
        if term is None:
            raise KeyError(f"no such term: {name}")
        return term
