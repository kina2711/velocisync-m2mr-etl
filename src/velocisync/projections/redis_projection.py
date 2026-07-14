"""Redis cache projection for canonical activity-event documents."""

from __future__ import annotations

import json
from typing import Any, Protocol

from velocisync.projections.mongo_projection import _document
from velocisync.streaming.cdc_contract import CdcChange


class RedisClient(Protocol):
    def set(self, name: str, value: str, ex: int) -> object: ...
    def delete(self, *names: str) -> object: ...


class RedisProjection:
    def __init__(self, client: RedisClient, ttl_seconds: int = 3600) -> None:
        self.client = client
        self.ttl_seconds = ttl_seconds

    def apply(self, change: CdcChange) -> None:
        key = self.key(change.event_id)
        if change.operation == "d":
            self.client.delete(key)
            return
        assert change.after is not None
        self.client.set(key, json.dumps(_document(change.after), sort_keys=True, default=str), ex=self.ttl_seconds)

    @staticmethod
    def key(event_id: str) -> str:
        return f"activity-event:{event_id}"
