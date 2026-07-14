"""Validate Debezium-like messages before a serving projection receives them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal


Operation = Literal["c", "r", "u", "d"]


@dataclass(frozen=True)
class CdcChange:
    operation: Operation
    event_id: str
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    topic: str
    partition: int
    offset: int


@dataclass(frozen=True)
class RejectedCdcMessage:
    reason_code: str
    detail: str
    raw_message: dict[str, Any]


def parse_cdc_message(message: dict[str, Any], topic: str, partition: int, offset: int) -> CdcChange | RejectedCdcMessage:
    payload = message.get("payload")
    if not isinstance(payload, dict):
        return RejectedCdcMessage("INVALID_CDC_PAYLOAD", "payload must be an object", message)
    operation = payload.get("op")
    if operation not in {"c", "r", "u", "d"}:
        return RejectedCdcMessage("INVALID_CDC_OPERATION", "op must be c, r, u, or d", message)
    before = payload.get("before")
    after = payload.get("after")
    if before is not None and not isinstance(before, dict):
        return RejectedCdcMessage("INVALID_CDC_BEFORE", "before must be object or null", message)
    if after is not None and not isinstance(after, dict):
        return RejectedCdcMessage("INVALID_CDC_AFTER", "after must be object or null", message)
    row = before if operation == "d" else after
    if not isinstance(row, dict) or not isinstance(row.get("event_id"), str) or not row["event_id"].strip():
        return RejectedCdcMessage("MISSING_CDC_EVENT_ID", "the applicable before/after row needs event_id", message)
    if operation != "d":
        required = {"event_type", "occurred_at", "actor_id", "repository_id"}
        missing = sorted(name for name in required if row.get(name) in (None, ""))
        if missing:
            return RejectedCdcMessage("INVALID_CDC_CANONICAL_ROW", f"missing required fields: {', '.join(missing)}", message)
    return CdcChange(operation=operation, event_id=row["event_id"], before=before, after=after, topic=topic, partition=partition, offset=offset)
