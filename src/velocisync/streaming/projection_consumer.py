"""Apply CDC records once per checkpoint while retaining retry safety."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Any, Iterable, Protocol

from velocisync.projections.mongo_projection import MongoProjection
from velocisync.projections.redis_projection import RedisProjection
from velocisync.streaming.cdc_contract import CdcChange, RejectedCdcMessage, parse_cdc_message


class Projection(Protocol):
    def apply(self, change: CdcChange) -> None: ...


@dataclass(frozen=True)
class ConsumerOutcome:
    applied: int
    skipped: int
    rejected: int


class SqliteCheckpointStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection
        self.connection.execute(
            """CREATE TABLE IF NOT EXISTS cdc_checkpoint (
            topic TEXT NOT NULL, partition_id INTEGER NOT NULL, offset_value INTEGER NOT NULL,
            PRIMARY KEY (topic, partition_id))"""
        )
        self.connection.commit()

    def is_processed(self, topic: str, partition: int, offset: int) -> bool:
        row = self.connection.execute(
            "SELECT offset_value FROM cdc_checkpoint WHERE topic=? AND partition_id=?", (topic, partition)
        ).fetchone()
        return row is not None and offset <= row[0]

    def commit(self, topic: str, partition: int, offset: int) -> None:
        self.connection.execute(
            """INSERT INTO cdc_checkpoint (topic, partition_id, offset_value) VALUES (?, ?, ?)
            ON CONFLICT(topic, partition_id) DO UPDATE SET offset_value=excluded.offset_value""",
            (topic, partition, offset),
        )
        self.connection.commit()


class ProjectionConsumer:
    def __init__(self, checkpoints: SqliteCheckpointStore, projections: Iterable[Projection]) -> None:
        self.checkpoints = checkpoints
        self.projections = list(projections)

    def consume(self, records: Iterable[tuple[dict[str, Any], str, int, int]]) -> ConsumerOutcome:
        applied = skipped = rejected = 0
        for message, topic, partition, offset in records:
            if self.checkpoints.is_processed(topic, partition, offset):
                skipped += 1
                continue
            parsed = parse_cdc_message(message, topic, partition, offset)
            if isinstance(parsed, RejectedCdcMessage):
                rejected += 1
                continue
            for projection in self.projections:
                projection.apply(parsed)
            self.checkpoints.commit(topic, partition, offset)
            applied += 1
        return ConsumerOutcome(applied=applied, skipped=skipped, rejected=rejected)
