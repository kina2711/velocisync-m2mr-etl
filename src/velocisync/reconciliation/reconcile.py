"""Deterministic count-and-key reconciliation for canonical partition loads."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Iterable, Protocol
from uuid import uuid4


class ReconciliationConnection(Protocol):
    def execute(self, statement: str, parameters: tuple[object, ...] = ()) -> object: ...
    def commit(self) -> None: ...


@dataclass(frozen=True)
class ReconciliationResult:
    reconciliation_id: str
    source_partition: str
    target_name: str
    expected_count: int
    target_count: int
    expected_checksum: str
    target_checksum: str
    status: str
    reason: str
    compared_at: str


def checksum_keys(keys: Iterable[str]) -> str:
    digest = hashlib.sha256()
    for key in sorted(set(keys)):
        digest.update(key.encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


def reconcile_canonical_partition(connection: ReconciliationConnection, source_partition: str, expected_event_ids: Iterable[str]) -> ReconciliationResult:
    expected_keys = set(expected_event_ids)
    rows = connection.execute(
        "SELECT event_id FROM canonical_activity_event WHERE source_partition = ? ORDER BY event_id", (source_partition,)
    ).fetchall()
    target_keys = [str(row[0]) for row in rows]
    expected_checksum = checksum_keys(expected_keys)
    target_checksum = checksum_keys(target_keys)
    status = "pass" if len(expected_keys) == len(target_keys) and expected_checksum == target_checksum else "fail"
    reason = "counts and immutable-key checksums match" if status == "pass" else "canonical keys differ from accepted source keys"
    result = ReconciliationResult(
        reconciliation_id=str(uuid4()), source_partition=source_partition, target_name="canonical_sqlite",
        expected_count=len(expected_keys), target_count=len(target_keys), expected_checksum=expected_checksum,
        target_checksum=target_checksum, status=status, reason=reason, compared_at=datetime.now(UTC).isoformat(),
    )
    connection.execute(
        """INSERT INTO reconciliation_result (
        reconciliation_id, source_partition, target_name, expected_count, target_count,
        expected_checksum, target_checksum, status, reason, compared_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            result.reconciliation_id, result.source_partition, result.target_name, result.expected_count,
            result.target_count, result.expected_checksum, result.target_checksum, result.status,
            result.reason, result.compared_at,
        ),
    )
    connection.commit()
    return result
