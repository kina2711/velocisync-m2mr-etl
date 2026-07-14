"""Idempotent MongoDB event projection."""

from __future__ import annotations

import json
from typing import Any, Protocol

from velocisync.streaming.cdc_contract import CdcChange


class MongoCollection(Protocol):
    def replace_one(self, filter: dict[str, Any], replacement: dict[str, Any], upsert: bool = False) -> object: ...
    def delete_one(self, filter: dict[str, Any]) -> object: ...


class MongoProjection:
    def __init__(self, collection: MongoCollection) -> None:
        self.collection = collection

    def apply(self, change: CdcChange) -> None:
        if change.operation == "d":
            self.collection.delete_one({"_id": change.event_id})
            return
        assert change.after is not None
        self.collection.replace_one({"_id": change.event_id}, _document(change.after), upsert=True)


def _document(row: dict[str, Any]) -> dict[str, Any]:
    raw_event = row.get("raw_event")
    if isinstance(raw_event, str):
        raw_event = json.loads(raw_event)
    return {
        "_id": row["event_id"], "event_type": row["event_type"], "occurred_at": row["occurred_at"],
        "is_public": bool(row.get("is_public", True)), "actor_id": row["actor_id"],
        "repository_id": row["repository_id"], "raw_event": raw_event,
        "source_partition": row.get("source_partition"), "contract_version": row.get("contract_version"),
    }
