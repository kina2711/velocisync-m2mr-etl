"""Typed entities at the canonical data boundary."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class Actor:
    actor_id: int
    login: str
    gravatar_id: str
    url: str
    avatar_url: str


@dataclass(frozen=True)
class Repository:
    repository_id: int
    name: str
    url: str


@dataclass(frozen=True)
class CanonicalActivityEvent:
    event_id: str
    event_type: str
    occurred_at: datetime
    is_public: bool
    actor: Actor
    repository: Repository
    raw_event: dict[str, Any]
    source_partition: str
    source_line_number: int
    contract_version: str = "activity-event-v1"


@dataclass(frozen=True)
class RejectedEvent:
    source_partition: str
    source_line_number: int
    reason_code: str
    reason_detail: str
    raw_event: dict[str, Any]
