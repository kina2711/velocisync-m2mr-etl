"""Persistent accounting for an attempted partition load."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Protocol
from uuid import uuid4


@dataclass(frozen=True)
class LoadAudit:
    load_id: str
    source_partition: str
    started_at: str
    completed_at: str
    source_count: int
    inserted_count: int
    duplicate_count: int
    rejected_count: int
    status: str

    @property
    def valid_count(self) -> int:
        return self.inserted_count + self.duplicate_count

    @property
    def accounting_count(self) -> int:
        return self.valid_count + self.rejected_count


class AuditConnection(Protocol):
    def execute(self, statement: str, parameters: tuple[object, ...] = ()) -> object: ...
    def commit(self) -> None: ...


def new_audit(source_partition: str, started_at: str, source_count: int, inserted_count: int, duplicate_count: int, rejected_count: int) -> LoadAudit:
    status = "completed" if source_count == inserted_count + duplicate_count + rejected_count else "failed_accounting"
    return LoadAudit(
        load_id=str(uuid4()),
        source_partition=source_partition,
        started_at=started_at,
        completed_at=datetime.now(UTC).isoformat(),
        source_count=source_count,
        inserted_count=inserted_count,
        duplicate_count=duplicate_count,
        rejected_count=rejected_count,
        status=status,
    )


def persist_audit(connection: AuditConnection, audit: LoadAudit) -> None:
    fields = asdict(audit)
    connection.execute(
        """INSERT INTO load_audit (
        load_id, source_partition, started_at, completed_at, source_count, valid_count,
        inserted_count, duplicate_count, rejected_count, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            fields["load_id"], fields["source_partition"], fields["started_at"], fields["completed_at"],
            fields["source_count"], audit.valid_count, fields["inserted_count"], fields["duplicate_count"],
            fields["rejected_count"], fields["status"],
        ),
    )
    connection.commit()
