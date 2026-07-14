"""Idempotent canonical persistence through a minimal DB-API interface."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Literal, Protocol

from velocisync.domain.entities import CanonicalActivityEvent
from velocisync.domain.quality import CONFLICTING_EVENT_ID


WriteOutcome = Literal["inserted", "duplicate"]


class Cursor(Protocol):
    def execute(self, statement: str, parameters: tuple[object, ...] = ()) -> object: ...
    def fetchone(self) -> tuple[object, ...] | None: ...


class Connection(Protocol):
    def cursor(self) -> Cursor: ...
    def commit(self) -> None: ...


class ConflictingEventError(ValueError):
    """The same immutable event ID arrived with different source content."""

    reason_code = CONFLICTING_EVENT_ID


class CanonicalRepository:
    """Persist canonical events once while retaining a conflict signal.

    SQLite is supported for tests; MySQL uses `%s` placeholders. Production
    schema migrations define the same columns and unique event-ID constraint.
    """

    def __init__(
        self, connection: Connection, dialect: Literal["sqlite", "mysql"] = "mysql", commit_on_write: bool = True
    ) -> None:
        self.connection = connection
        self.placeholder = "?" if dialect == "sqlite" else "%s"
        self.dialect = dialect
        self.commit_on_write = commit_on_write

    def write_event(self, event: CanonicalActivityEvent) -> WriteOutcome:
        cursor = self.connection.cursor()
        payload_hash = _event_hash(event.raw_event)
        existing = self._existing_hash(cursor, event.event_id)
        if existing is not None:
            if existing == payload_hash:
                return "duplicate"
            raise ConflictingEventError(f"event_id {event.event_id} has a conflicting payload")

        self._upsert_actor(cursor, event, self._now())
        self._upsert_repository(cursor, event, self._now())
        fields = (
            event.event_id,
            event.event_type,
            event.occurred_at.isoformat(),
            int(event.is_public),
            event.actor.actor_id,
            event.repository.repository_id,
            json.dumps(event.raw_event, sort_keys=True, separators=(",", ":")),
            payload_hash,
            event.source_partition,
            event.source_line_number,
            event.contract_version,
            self._now(),
        )
        columns = "event_id, event_type, occurred_at, is_public, actor_id, repository_id, raw_event, payload_hash, source_partition, source_line_number, contract_version, ingested_at"
        placeholders = ", ".join([self.placeholder] * len(fields))
        cursor.execute(f"INSERT INTO canonical_activity_event ({columns}) VALUES ({placeholders})", fields)
        if self.commit_on_write:
            self.connection.commit()
        return "inserted"

    def _existing_hash(self, cursor: Cursor, event_id: str) -> str | None:
        cursor.execute(f"SELECT payload_hash FROM canonical_activity_event WHERE event_id = {self.placeholder}", (event_id,))
        row = cursor.fetchone()
        return str(row[0]) if row else None

    def _upsert_actor(self, cursor: Cursor, event: CanonicalActivityEvent, observed_at: str) -> None:
        actor = event.actor
        if self.dialect == "sqlite":
            statement = """INSERT INTO actor (actor_id, login, gravatar_id, url, avatar_url, first_seen_at, last_seen_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(actor_id) DO UPDATE SET login=excluded.login, gravatar_id=excluded.gravatar_id,
                url=excluded.url, avatar_url=excluded.avatar_url, last_seen_at=excluded.last_seen_at"""
        else:
            statement = """INSERT INTO actor (actor_id, login, gravatar_id, url, avatar_url, first_seen_at, last_seen_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE login=VALUES(login), gravatar_id=VALUES(gravatar_id), url=VALUES(url),
                avatar_url=VALUES(avatar_url), last_seen_at=VALUES(last_seen_at)"""
        cursor.execute(statement, (actor.actor_id, actor.login, actor.gravatar_id, actor.url, actor.avatar_url, observed_at, observed_at))

    def _upsert_repository(self, cursor: Cursor, event: CanonicalActivityEvent, observed_at: str) -> None:
        repository = event.repository
        if self.dialect == "sqlite":
            statement = """INSERT INTO repository (repository_id, name, url, first_seen_at, last_seen_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(repository_id) DO UPDATE SET name=excluded.name, url=excluded.url, last_seen_at=excluded.last_seen_at"""
        else:
            statement = """INSERT INTO repository (repository_id, name, url, first_seen_at, last_seen_at)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE name=VALUES(name), url=VALUES(url), last_seen_at=VALUES(last_seen_at)"""
        cursor.execute(statement, (repository.repository_id, repository.name, repository.url, observed_at, observed_at))

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()


def _event_hash(raw_event: dict[object, object]) -> str:
    canonical_json = json.dumps(raw_event, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical_json.encode()).hexdigest()
