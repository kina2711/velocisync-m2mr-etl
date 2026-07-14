"""Validate a source event and construct its canonical representation."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from velocisync.domain.entities import Actor, CanonicalActivityEvent, RejectedEvent, Repository
from velocisync.domain import quality


def normalize_event(
    raw_event: dict[str, Any], source_partition: str, source_line_number: int
) -> CanonicalActivityEvent | RejectedEvent:
    """Return an accepted canonical event or an explainable rejection.

    Validation keeps the original event intact for audit. It deliberately does
    not require optional event-specific payload attributes or organization data.
    """
    event_id = raw_event.get("id")
    if not isinstance(event_id, str) or not event_id.strip():
        return _reject(raw_event, source_partition, source_line_number, quality.MISSING_EVENT_ID, "id must be a non-empty string")

    event_type = raw_event.get("type")
    if not isinstance(event_type, str) or not event_type.strip():
        return _reject(raw_event, source_partition, source_line_number, quality.MISSING_EVENT_TYPE, "type must be a non-empty string")

    occurred_at = _parse_timestamp(raw_event.get("created_at"))
    if occurred_at is None:
        return _reject(raw_event, source_partition, source_line_number, quality.INVALID_OCCURRED_AT, "created_at must be ISO-8601 UTC")

    actor = _actor(raw_event.get("actor"))
    if isinstance(actor, str):
        return _reject(raw_event, source_partition, source_line_number, actor, "actor.id must be an integer")

    repository = _repository(raw_event.get("repo"))
    if isinstance(repository, str):
        return _reject(raw_event, source_partition, source_line_number, repository, "repo.id must be an integer")

    return CanonicalActivityEvent(
        event_id=event_id,
        event_type=event_type,
        occurred_at=occurred_at,
        is_public=bool(raw_event.get("public", False)),
        actor=actor,
        repository=repository,
        raw_event=raw_event,
        source_partition=source_partition,
        source_line_number=source_line_number,
    )


def _parse_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def _actor(value: Any) -> Actor | str:
    if not isinstance(value, dict):
        return quality.INVALID_ACTOR
    actor_id = value.get("id")
    if not isinstance(actor_id, int):
        return quality.MISSING_ACTOR_ID
    return Actor(
        actor_id=actor_id,
        login=str(value.get("login", "")),
        gravatar_id=str(value.get("gravatar_id", "")),
        url=str(value.get("url", "")),
        avatar_url=str(value.get("avatar_url", "")),
    )


def _repository(value: Any) -> Repository | str:
    if not isinstance(value, dict):
        return quality.INVALID_REPOSITORY
    repository_id = value.get("id")
    if not isinstance(repository_id, int):
        return quality.MISSING_REPOSITORY_ID
    return Repository(repository_id=repository_id, name=str(value.get("name", "")), url=str(value.get("url", "")))


def _reject(
    raw_event: dict[str, Any], source_partition: str, source_line_number: int, reason_code: str, reason_detail: str
) -> RejectedEvent:
    return RejectedEvent(
        source_partition=source_partition,
        source_line_number=source_line_number,
        reason_code=reason_code,
        reason_detail=reason_detail,
        raw_event=raw_event,
    )
