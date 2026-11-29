"""Isolated SQLite persistence for the S1 validation study."""

from __future__ import annotations

import json
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class S1Database:
    """S1 store. This class never opens the Phase 4a database."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA journal_mode=WAL")
        return connection

    def initialise(self) -> None:
        with self.connect() as db:
            db.executescript(
                """
                CREATE TABLE IF NOT EXISTS items (
                    case_id TEXT PRIMARY KEY,
                    axis TEXT NOT NULL,
                    format TEXT NOT NULL CHECK(format IN ('pair','rank3')),
                    payload_json TEXT NOT NULL,
                    reviewer_username TEXT NOT NULL,
                    queue_rank INTEGER NOT NULL,
                    is_control INTEGER NOT NULL DEFAULT 0,
                    control_kind TEXT,
                    llm_suggestion_json TEXT,
                    UNIQUE(reviewer_username, queue_rank)
                );
                CREATE TABLE IF NOT EXISTS annotations (
                    case_id TEXT PRIMARY KEY REFERENCES items(case_id),
                    reviewer_username TEXT NOT NULL,
                    state TEXT NOT NULL DEFAULT 'draft' CHECK(state IN ('draft','submitted')),
                    answer_json TEXT NOT NULL DEFAULT '{}',
                    version INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS revisions (
                    revision_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_id TEXT NOT NULL,
                    reviewer_username TEXT NOT NULL,
                    old_answer_json TEXT NOT NULL,
                    new_answer_json TEXT NOT NULL,
                    old_state TEXT,
                    new_state TEXT NOT NULL,
                    old_version INTEGER NOT NULL,
                    new_version INTEGER NOT NULL,
                    changed_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS batches (
                    reviewer_username TEXT PRIMARY KEY,
                    finished_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_s1_queue
                    ON items(reviewer_username, queue_rank);
                -- The dataset is shown to annotators; the human version never is (kept for the analysis).
                CREATE TABLE IF NOT EXISTS item_meta (
                    case_id TEXT PRIMARY KEY REFERENCES items(case_id),
                    dataset TEXT NOT NULL,
                    human_versions_json TEXT NOT NULL
                );
                """
            )

    def import_items(self, items: Iterable[Mapping[str, Any]], reviewer: str) -> dict[str, int]:
        inserted = unchanged = 0
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            for item in items:
                payload = dict(item)
                case_id = str(payload["case_id"])
                is_control = int(bool(payload.pop("_is_control", False)))
                control_kind = payload.pop("_control_kind", None)
                existing = db.execute(
                    "SELECT payload_json, reviewer_username, queue_rank FROM items WHERE case_id=?",
                    (case_id,),
                ).fetchone()
                rank = int(payload.pop("_queue_rank")) if "_queue_rank" in payload else inserted + unchanged
                encoded = _json(payload)
                if existing:
                    if (existing["payload_json"], existing["reviewer_username"], existing["queue_rank"]) != (encoded, reviewer, rank):
                        raise ValueError(f"S1 item {case_id} already exists with different content")
                    unchanged += 1
                    continue
                db.execute(
                    "INSERT INTO items(case_id,axis,format,payload_json,reviewer_username,queue_rank,is_control,control_kind) VALUES(?,?,?,?,?,?,?,?)",
                    (case_id, payload["axis"], payload["format"], encoded, reviewer, rank,
                     is_control, control_kind),
                )
                inserted += 1
            db.execute("INSERT OR IGNORE INTO batches(reviewer_username) VALUES(?)", (reviewer,))
        return {"inserted": inserted, "unchanged": unchanged}

    def import_suggestions(self, rows: Iterable[Mapping[str, Any]]) -> dict[str, int]:
        loaded = 0
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            for row in rows:
                result = db.execute(
                    "UPDATE items SET llm_suggestion_json=? WHERE case_id=?",
                    (_json(row["suggestion"]), str(row["case_id"])),
                )
                if result.rowcount != 1:
                    raise ValueError(f"unknown S1 case_id in suggestions: {row['case_id']}")
                loaded += 1
        return {"loaded": loaded}

    def archive(self, username: str, label: str) -> dict[str, Any]:
        """Retire a reviewer's round without deleting it: items, answers, revisions and meta move to
        `archive-<label>-<username>` with case ids prefixed `<label>:`, so a new round can reuse the case ids."""
        target, prefix = f"archive-{label}-{username}", f"{label}:"
        connection = sqlite3.connect(self.path)
        try:
            connection.execute("PRAGMA foreign_keys=OFF")  # case ids change in every table within one transaction
            connection.execute("BEGIN IMMEDIATE")
            ids = [r[0] for r in connection.execute("SELECT case_id FROM items WHERE reviewer_username=?", (username,))]
            clash = connection.execute(
                f"SELECT COUNT(*) FROM items WHERE case_id IN ({','.join('?' * len(ids))})", [prefix + i for i in ids]).fetchone()[0] if ids else 0
            if clash:
                raise ValueError(f"archive label {label!r} already used for some of {username}'s items")
            submitted = connection.execute(
                "SELECT COUNT(*) FROM annotations a JOIN items i ON i.case_id=a.case_id WHERE i.reviewer_username=? AND a.state='submitted'",
                (username,)).fetchone()[0]
            for table in ("annotations", "revisions"):
                connection.execute(f"UPDATE {table} SET case_id=?||case_id, reviewer_username=? WHERE case_id IN "
                                   "(SELECT case_id FROM items WHERE reviewer_username=?)", (prefix, target, username))
            connection.execute("UPDATE item_meta SET case_id=?||case_id WHERE case_id IN "
                               "(SELECT case_id FROM items WHERE reviewer_username=?)", (prefix, username))
            connection.execute("UPDATE items SET case_id=?||case_id, reviewer_username=? WHERE reviewer_username=?",
                               (prefix, target, username))
            connection.execute("DELETE FROM batches WHERE reviewer_username=?", (username,))
            connection.execute("INSERT OR IGNORE INTO batches(reviewer_username) VALUES(?)", (target,))
            problems = connection.execute("PRAGMA foreign_key_check").fetchall()
            if problems:
                raise ValueError(f"archive would break references: {problems[:3]}")
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
        return {"archived_items": len(ids), "submitted_answers": submitted, "archived_as": target}

    def mix(self, username: str, case_ids: list[str], keep_first: int, seed: int) -> dict[str, Any]:
        """Spread these (newly appended) items evenly among the reviewer's pending items. Items with an answer (draft or
        submitted) and the first `keep_first` pending items stay at the front, in their order; the other pending items
        keep their relative order."""
        import random

        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            queue = [r["case_id"] for r in db.execute(
                "SELECT case_id FROM items WHERE reviewer_username=? ORDER BY queue_rank", (username,))]
            new = set(case_ids)
            if missing := new - set(queue):
                raise ValueError(f"not in {username}'s queue: {sorted(missing)[:5]}")
            answered = {r["case_id"] for r in db.execute(
                "SELECT a.case_id FROM annotations a JOIN items i ON i.case_id=a.case_id WHERE i.reviewer_username=?", (username,))}
            if answered & new:
                raise ValueError("some items to mix already have an answer")
            front = [c for c in queue if c in answered]
            pending = [c for c in queue if c not in answered and c not in new]
            front += pending[:keep_first]
            rest = pending[keep_first:]
            added = [c for c in queue if c in new]
            random.Random(seed).shuffle(added)
            # new item k goes after about (k + 1) * len(rest) / (len(added) + 1) of the remaining pending items
            slots: dict[int, list[str]] = {}
            for k, c in enumerate(added):
                slots.setdefault(round((k + 1) * len(rest) / (len(added) + 1)), []).append(c)
            mixed = []
            for i in range(len(rest) + 1):
                mixed += slots.get(i, [])
                if i < len(rest):
                    mixed.append(rest[i])
            order = front + mixed
            assert sorted(order) == sorted(queue)
            offset = len(queue) + 1
            db.execute("UPDATE items SET queue_rank=queue_rank+? WHERE reviewer_username=?", (offset * 2, username))
            for rank, case_id in enumerate(order):
                db.execute("UPDATE items SET queue_rank=? WHERE case_id=?", (rank, case_id))
        return {"reviewer": username, "mixed": len(added), "kept_in_front": len(front), "total": len(order)}

    def prioritize(self, username: str, case_ids: list[str]) -> dict[str, Any]:
        """Move these items to the front of the reviewer's queue, in this order; the rest keep their order."""
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            queue = [r["case_id"] for r in db.execute(
                "SELECT case_id FROM items WHERE reviewer_username=? ORDER BY queue_rank", (username,))]
            missing = [c for c in case_ids if c not in queue]
            if missing or len(set(case_ids)) != len(case_ids):
                raise ValueError(f"not in {username}'s queue or repeated: {missing or case_ids}")
            order = list(case_ids) + [c for c in queue if c not in set(case_ids)]
            offset = len(queue) + 1  # leave UNIQUE(reviewer, queue_rank) free while renumbering
            db.execute("UPDATE items SET queue_rank=queue_rank+? WHERE reviewer_username=?", (offset * 2, username))
            for rank, case_id in enumerate(order):
                db.execute("UPDATE items SET queue_rank=? WHERE case_id=?", (rank, case_id))
        return {"reviewer": username, "first": order[: len(case_ids)], "total": len(order)}

    def import_meta(self, rows: Iterable[Mapping[str, Any]]) -> dict[str, int]:
        loaded = 0
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            for row in rows:
                case_id = str(row["case_id"])
                if not db.execute("SELECT 1 FROM items WHERE case_id=?", (case_id,)).fetchone():
                    raise ValueError(f"unknown S1 case_id in metadata: {case_id}")
                db.execute(
                    "INSERT INTO item_meta(case_id,dataset,human_versions_json) VALUES(?,?,?) "
                    "ON CONFLICT(case_id) DO UPDATE SET dataset=excluded.dataset,human_versions_json=excluded.human_versions_json",
                    (case_id, str(row["dataset"]), _json(sorted(row["human_versions"]))),
                )
                loaded += 1
        return {"loaded": loaded}

    def _task(self, row: sqlite3.Row, username: str) -> dict[str, Any]:
        payload = json.loads(row["payload_json"])
        answer = json.loads(row["answer_json"] or "{}")
        suggestion = json.loads(row["llm_suggestion_json"]) if row["llm_suggestion_json"] else None
        submitted = row["state"] == "submitted"
        if row["dataset"] is not None:
            payload["dataset"] = row["dataset"]
            # A submitted answer is locked. Which version is the human one is never shown (it would teach reviewers
            # to recognise it); it stays in item_meta for the analysis.
            payload["reveal"] = {"locked": True} if submitted else None
        return payload | {
            "queue_rank": row["queue_rank"],
            "llm_suggestion": suggestion,
            "previous_ideals": self._previous_ideals(row["case_id"], username, str(payload.get("original", ""))),
            "annotation": {"answer": answer, "state": row["state"] or "draft", "version": row["version"] or 0},
            "reviewer_username": username,
        }

    def _previous_ideals(self, case_id: str, username: str, original: str) -> list[dict[str, Any]]:
        """Ideal versions this reviewer already wrote for the same original sentence in other items (asked for by
        reviewers, 29 Nov 2026), so one sentence keeps one ideal version. Newest first, one entry per distinct text."""
        key = " ".join(original.split())
        if not key:
            return []
        with self.connect() as db:
            rows = db.execute(
                """SELECT i.case_id, i.axis, i.payload_json, a.state, a.answer_json FROM items i
                   JOIN annotations a ON a.case_id=i.case_id
                   WHERE i.reviewer_username=? AND i.case_id!=?
                   AND COALESCE(json_extract(a.answer_json,'$.ideal_simplification'),'')!=''
                   ORDER BY a.updated_at DESC""",
                (username, case_id),
            ).fetchall()
        found, seen = [], set()
        for row in rows:
            if " ".join(str(json.loads(row["payload_json"]).get("original", "")).split()) != key:
                continue
            ideal = str(json.loads(row["answer_json"]).get("ideal_simplification", "")).strip()
            if ideal and ideal not in seen:
                seen.add(ideal)
                found.append({"case_id": row["case_id"], "axis": row["axis"], "state": row["state"], "ideal_simplification": ideal})
        return found

    def get(self, case_id: str, username: str) -> dict[str, Any]:
        with self.connect() as db:
            row = db.execute(
                """SELECT i.*, a.answer_json, a.state, a.version, m.dataset, m.human_versions_json FROM items i
                   LEFT JOIN annotations a ON a.case_id=i.case_id LEFT JOIN item_meta m ON m.case_id=i.case_id
                   WHERE i.case_id=? AND i.reviewer_username=?""",
                (case_id, username),
            ).fetchone()
        if not row:
            raise KeyError(case_id)
        return self._task(row, username)

    def next(self, username: str) -> dict[str, Any] | None:
        with self.connect() as db:
            row = db.execute(
                """SELECT i.*, a.answer_json, a.state, a.version, m.dataset, m.human_versions_json FROM items i
                   LEFT JOIN annotations a ON a.case_id=i.case_id LEFT JOIN item_meta m ON m.case_id=i.case_id
                   WHERE i.reviewer_username=? AND COALESCE(a.state,'draft')!='submitted'
                   ORDER BY i.queue_rank LIMIT 1""",
                (username,),
            ).fetchone()
        return self._task(row, username) if row else None

    def list_items(self, username: str) -> list[dict[str, Any]]:
        with self.connect() as db:
            rows = db.execute(
                """SELECT i.case_id,i.axis,i.format,i.queue_rank,
                          COALESCE(a.state,'draft') state,COALESCE(a.version,0) version
                   FROM items i LEFT JOIN annotations a ON a.case_id=i.case_id
                   WHERE i.reviewer_username=? ORDER BY i.queue_rank""", (username,)
            ).fetchall()
        return [dict(row) for row in rows]

    def save(self, case_id: str, username: str, answer: Mapping[str, Any], expected_version: int, submit: bool) -> dict[str, Any]:
        now = _now()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            item = db.execute("SELECT 1 FROM items WHERE case_id=? AND reviewer_username=?", (case_id, username)).fetchone()
            if not item:
                raise KeyError(case_id)
            batch = db.execute("SELECT finished_at FROM batches WHERE reviewer_username=?", (username,)).fetchone()
            if batch and batch["finished_at"]:
                raise ValueError("the S1 batch is finished and can no longer be changed")
            old = db.execute("SELECT * FROM annotations WHERE case_id=?", (case_id,)).fetchone()
            revealed = db.execute("SELECT 1 FROM item_meta WHERE case_id=?", (case_id,)).fetchone()
            if old and old["state"] == "submitted" and revealed:
                raise ValueError("this answer is submitted and locked")
            old_version = int(old["version"]) if old else 0
            if old_version != expected_version:
                raise ValueError(f"stale S1 version: expected {expected_version}, current {old_version}")
            old_answer = old["answer_json"] if old else "{}"
            old_state = old["state"] if old else None
            new_state = "submitted" if submit else "draft"
            new_version = old_version + 1
            encoded = _json(dict(answer))
            db.execute(
                """INSERT INTO annotations(case_id,reviewer_username,state,answer_json,version,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,?) ON CONFLICT(case_id) DO UPDATE SET
                   state=excluded.state,answer_json=excluded.answer_json,version=excluded.version,updated_at=excluded.updated_at""",
                (case_id, username, new_state, encoded, new_version, now, now),
            )
            db.execute(
                "INSERT INTO revisions(case_id,reviewer_username,old_answer_json,new_answer_json,old_state,new_state,old_version,new_version,changed_at) VALUES(?,?,?,?,?,?,?,?,?)",
                (case_id, username, old_answer, encoded, old_state, new_state, old_version, new_version, now),
            )
        return {"answer": dict(answer), "state": new_state, "version": new_version}

    def reopen(self, case_id: str) -> dict[str, Any]:
        """Return a submitted item to its reviewer as a draft (admin repair; the revision history keeps the submission).

        A skipped item gets back the last draft written before the skip, so the reviewer's work is not lost.
        """
        now = _now()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            old = db.execute("SELECT * FROM annotations WHERE case_id=?", (case_id,)).fetchone()
            if not old or old["state"] != "submitted":
                raise ValueError(f"{case_id} is not submitted")
            answer = json.loads(old["answer_json"] or "{}")
            if answer.get("skipped") is True:
                draft = db.execute(
                    """SELECT new_answer_json FROM revisions WHERE case_id=? AND new_state='draft'
                       AND json_extract(new_answer_json,'$.skipped') IS NOT 1 ORDER BY revision_id DESC LIMIT 1""",
                    (case_id,),
                ).fetchone()
                answer = json.loads(draft["new_answer_json"]) if draft else {}
            encoded, version = _json(answer), int(old["version"]) + 1
            db.execute("UPDATE annotations SET state='draft',answer_json=?,version=?,updated_at=? WHERE case_id=?", (encoded, version, now, case_id))
            db.execute(
                "INSERT INTO revisions(case_id,reviewer_username,old_answer_json,new_answer_json,old_state,new_state,old_version,new_version,changed_at) VALUES(?,?,?,?,?,?,?,?,?)",
                (case_id, old["reviewer_username"], old["answer_json"], encoded, "submitted", "draft", old["version"], version, now),
            )
        return {"case_id": case_id, "reviewer": old["reviewer_username"], "state": "draft", "version": version, "restored_answer": answer}

    def progress(self, username: str | None = None) -> dict[str, Any]:
        where, args = ("WHERE i.reviewer_username=?", (username,)) if username else ("", ())
        with self.connect() as db:
            rows = db.execute(
                f"""SELECT i.reviewer_username,COUNT(*) total,
                    SUM(CASE WHEN a.state='submitted' THEN 1 ELSE 0 END) done,
                    MAX(b.finished_at) finished_at FROM items i
                    LEFT JOIN annotations a ON a.case_id=i.case_id
                    LEFT JOIN batches b ON b.reviewer_username=i.reviewer_username
                    {where} GROUP BY i.reviewer_username""", args
            ).fetchall()
        return {"reviewers": [dict(row) for row in rows]}

    def finish(self, username: str) -> None:
        progress = self.progress(username)["reviewers"]
        if not progress or progress[0]["done"] != progress[0]["total"]:
            raise ValueError("all S1 items must be submitted before finishing the batch")
        with self.connect() as db:
            db.execute("UPDATE batches SET finished_at=? WHERE reviewer_username=?", (_now(), username))

    def export_rows(self) -> list[dict[str, Any]]:
        with self.connect() as db:
            rows = db.execute(
                """SELECT i.*,a.answer_json,a.state,a.version,a.updated_at FROM items i
                   LEFT JOIN annotations a ON a.case_id=i.case_id ORDER BY i.reviewer_username,i.queue_rank"""
            ).fetchall()
        output = []
        for row in rows:
            suggestion = json.loads(row["llm_suggestion_json"]) if row["llm_suggestion_json"] else None
            final = json.loads(row["answer_json"]) if row["answer_json"] else None
            output.append({
                "case_id": row["case_id"], "axis": row["axis"], "format": row["format"],
                "reviewer_username": row["reviewer_username"], "queue_rank": row["queue_rank"],
                "is_control": bool(row["is_control"]), "control_kind": row["control_kind"],
                "state": row["state"] or "unstarted", "version": row["version"] or 0,
                "llm_suggestion": suggestion, "human_final": final,
                "changed": suggestion is not None and final is not None and any(
                    suggestion.get(key) != final.get(key)
                    for key in ("choice", "ranks", "side_effect", "side_effect_version")
                    if key in suggestion or key in final
                ),
                "updated_at": row["updated_at"],
            })
        return output

    def backup(self, output: Path) -> dict[str, str]:
        output.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as source, sqlite3.connect(output) as target:
            source.backup(target)
        return {"database": str(output)}
