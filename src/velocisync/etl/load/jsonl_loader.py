"""Replay-safe JSON Lines loader with audit, quarantine, and reconciliation."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from velocisync.domain.entities import CanonicalActivityEvent, RejectedEvent
from velocisync.domain.quality import CONFLICTING_EVENT_ID
from velocisync.etl.load.canonical_repository import CanonicalRepository, ConflictingEventError
from velocisync.reconciliation.load_audit import LoadAudit, new_audit, persist_audit
from velocisync.reconciliation.reconcile import ReconciliationResult, reconcile_canonical_partition
from velocisync.etl.transform.normalize_event import normalize_event


@dataclass(frozen=True)
class BatchLoadResult:
    audit: LoadAudit
    reconciliation: ReconciliationResult


def load_partition(connection: sqlite3.Connection, source_path: Path) -> BatchLoadResult:
    """Load one file atomically enough for local replay validation.

    Each line is accounted for as inserted, duplicate, or rejected. A conflict
    is rejected rather than overwriting the immutable canonical event.
    """
    source_partition = source_path.name
    started_at = datetime.now(UTC).isoformat()
    repository = CanonicalRepository(connection, dialect="sqlite", commit_on_write=False)
    source_count = inserted_count = duplicate_count = rejected_count = 0
    accepted_event_ids: set[str] = set()

    with source_path.open("r", encoding="utf-8", errors="replace") as source:
        for source_line_number, line in enumerate(source, start=1):
            source_count += 1
            try:
                raw_event = json.loads(line)
            except json.JSONDecodeError as error:
                _persist_rejection(
                    connection,
                    RejectedEvent(source_partition, source_line_number, "MALFORMED_JSON", str(error), {"raw_line": line.rstrip()}),
                )
                rejected_count += 1
                continue
            if not isinstance(raw_event, dict):
                _persist_rejection(
                    connection,
                    RejectedEvent(source_partition, source_line_number, "INVALID_JSON_OBJECT", "line must decode to an object", {"raw": raw_event}),
                )
                rejected_count += 1
                continue

            normalized = normalize_event(raw_event, source_partition, source_line_number)
            if isinstance(normalized, RejectedEvent):
                _persist_rejection(connection, normalized)
                rejected_count += 1
                continue
            try:
                outcome = repository.write_event(normalized)
            except ConflictingEventError as error:
                _persist_rejection(
                    connection,
                    RejectedEvent(source_partition, source_line_number, CONFLICTING_EVENT_ID, str(error), raw_event),
                )
                rejected_count += 1
                continue
            accepted_event_ids.add(normalized.event_id)
            if outcome == "inserted":
                inserted_count += 1
            else:
                duplicate_count += 1

    audit = new_audit(source_partition, started_at, source_count, inserted_count, duplicate_count, rejected_count)
    persist_audit(connection, audit)
    reconciliation = reconcile_canonical_partition(connection, source_partition, accepted_event_ids)
    return BatchLoadResult(audit=audit, reconciliation=reconciliation)


def _persist_rejection(connection: sqlite3.Connection, rejected: RejectedEvent) -> None:
    connection.execute(
        """INSERT INTO rejected_event (
        rejection_id, source_partition, source_line_number, reason_code, reason_detail, raw_event, rejected_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            str(uuid4()), rejected.source_partition, rejected.source_line_number, rejected.reason_code,
            rejected.reason_detail, json.dumps(rejected.raw_event, sort_keys=True), datetime.now(UTC).isoformat(),
        ),
    )
