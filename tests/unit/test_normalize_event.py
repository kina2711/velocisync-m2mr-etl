import sqlite3

import pytest

from velocisync.domain.entities import CanonicalActivityEvent, RejectedEvent
from velocisync.domain.quality import CONFLICTING_EVENT_ID, INVALID_OCCURRED_AT, MISSING_EVENT_ID
from velocisync.etl.load.canonical_repository import CanonicalRepository, ConflictingEventError
from velocisync.etl.transform.normalize_event import normalize_event


def _valid_event() -> dict[str, object]:
    return {
        "id": "100",
        "type": "PushEvent",
        "public": True,
        "created_at": "2015-03-01T00:00:00Z",
        "actor": {"id": 10, "login": "octo", "gravatar_id": "", "url": "actor-url", "avatar_url": "avatar-url"},
        "repo": {"id": 20, "name": "octo/repo", "url": "repo-url"},
        "payload": {"size": 1},
    }


def _sqlite_repository() -> CanonicalRepository:
    connection = sqlite3.connect(":memory:")
    connection.executescript(
        """
        CREATE TABLE actor (actor_id INTEGER PRIMARY KEY, login TEXT, gravatar_id TEXT, url TEXT, avatar_url TEXT, first_seen_at TEXT, last_seen_at TEXT);
        CREATE TABLE repository (repository_id INTEGER PRIMARY KEY, name TEXT, url TEXT, first_seen_at TEXT, last_seen_at TEXT);
        CREATE TABLE canonical_activity_event (
          event_id TEXT PRIMARY KEY, event_type TEXT, occurred_at TEXT, is_public INTEGER, actor_id INTEGER, repository_id INTEGER,
          raw_event TEXT, payload_hash TEXT, source_partition TEXT, source_line_number INTEGER, contract_version TEXT, ingested_at TEXT
        );
        """
    )
    return CanonicalRepository(connection, dialect="sqlite")


def test_normalize_valid_event() -> None:
    normalized = normalize_event(_valid_event(), "2015-03-01-0.json", 1)

    assert isinstance(normalized, CanonicalActivityEvent)
    assert normalized.event_id == "100"
    assert normalized.actor.actor_id == 10
    assert normalized.repository.repository_id == 20
    assert normalized.occurred_at.isoformat() == "2015-03-01T00:00:00+00:00"


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [("id", None, MISSING_EVENT_ID), ("created_at", "bad-time", INVALID_OCCURRED_AT)],
)
def test_normalize_rejects_invalid_envelope(field: str, value: object, reason: str) -> None:
    raw_event = _valid_event()
    raw_event[field] = value

    normalized = normalize_event(raw_event, "part.json", 3)

    assert isinstance(normalized, RejectedEvent)
    assert normalized.reason_code == reason


def test_repository_is_idempotent_and_detects_conflict() -> None:
    event = normalize_event(_valid_event(), "part.json", 1)
    assert isinstance(event, CanonicalActivityEvent)
    repository = _sqlite_repository()

    assert repository.write_event(event) == "inserted"
    assert repository.write_event(event) == "duplicate"

    conflicting_raw = _valid_event()
    conflicting_raw["payload"] = {"size": 2}
    conflict = normalize_event(conflicting_raw, "part.json", 2)
    assert isinstance(conflict, CanonicalActivityEvent)
    with pytest.raises(ConflictingEventError) as error:
        repository.write_event(conflict)
    assert error.value.reason_code == CONFLICTING_EVENT_ID
