import json
import sqlite3

import pytest

from velocisync.projections.mongo_projection import MongoProjection
from velocisync.projections.redis_projection import RedisProjection
from velocisync.streaming.cdc_contract import CdcChange, RejectedCdcMessage, parse_cdc_message
from velocisync.streaming.projection_consumer import ProjectionConsumer, SqliteCheckpointStore


class FakeMongoCollection:
    def __init__(self) -> None:
        self.documents: dict[str, dict[str, object]] = {}
        self.fail = False

    def replace_one(self, filter: dict[str, object], replacement: dict[str, object], upsert: bool = False) -> None:
        if self.fail:
            raise RuntimeError("simulated Mongo outage")
        assert upsert is True
        self.documents[str(filter["_id"])] = replacement

    def delete_one(self, filter: dict[str, object]) -> None:
        self.documents.pop(str(filter["_id"]), None)


class FakeRedisClient:
    def __init__(self) -> None:
        self.values: dict[str, tuple[str, int]] = {}

    def set(self, name: str, value: str, ex: int) -> None:
        self.values[name] = (value, ex)

    def delete(self, *names: str) -> None:
        for name in names:
            self.values.pop(name, None)


def _row(event_id: str = "1", event_type: str = "PushEvent") -> dict[str, object]:
    return {
        "event_id": event_id, "event_type": event_type, "occurred_at": "2015-03-01T00:00:00Z",
        "is_public": 1, "actor_id": 10, "repository_id": 20,
        "raw_event": json.dumps({"id": event_id, "type": event_type}),
        "source_partition": "2015-03-01-0.json", "contract_version": "activity-event-v1",
    }


def _message(operation: str, before: dict[str, object] | None = None, after: dict[str, object] | None = None) -> dict[str, object]:
    return {"payload": {"op": operation, "before": before, "after": after}}


def _consumer(mongo: FakeMongoCollection, redis: FakeRedisClient) -> ProjectionConsumer:
    checkpoints = SqliteCheckpointStore(sqlite3.connect(":memory:"))
    return ProjectionConsumer(checkpoints, [MongoProjection(mongo), RedisProjection(redis, ttl_seconds=30)])


def test_cdc_contract_rejects_incomplete_canonical_row() -> None:
    parsed = parse_cdc_message(_message("c", after={"event_id": "1"}), "topic", 0, 1)
    assert isinstance(parsed, RejectedCdcMessage)
    assert parsed.reason_code == "INVALID_CDC_CANONICAL_ROW"


def test_projection_consumer_upserts_deletes_and_skips_replayed_offset() -> None:
    mongo, redis = FakeMongoCollection(), FakeRedisClient()
    consumer = _consumer(mongo, redis)
    create = _message("c", after=_row())

    first = consumer.consume([(create, "canonical.events", 0, 10)])
    replay = consumer.consume([(create, "canonical.events", 0, 10)])
    assert first.applied == 1
    assert replay.skipped == 1
    assert mongo.documents["1"]["event_type"] == "PushEvent"
    assert "activity-event:1" in redis.values

    update = _message("u", before=_row(), after=_row(event_type="WatchEvent"))
    delete = _message("d", before=_row(event_type="WatchEvent"), after=None)
    outcome = consumer.consume([(update, "canonical.events", 0, 11), (delete, "canonical.events", 0, 12)])
    assert outcome.applied == 2
    assert mongo.documents == {}
    assert redis.values == {}


def test_checkpoint_is_not_advanced_when_a_projection_fails() -> None:
    mongo, redis = FakeMongoCollection(), FakeRedisClient()
    consumer = _consumer(mongo, redis)
    message = _message("c", after=_row())
    mongo.fail = True
    with pytest.raises(RuntimeError, match="outage"):
        consumer.consume([(message, "canonical.events", 0, 20)])

    mongo.fail = False
    retry = consumer.consume([(message, "canonical.events", 0, 20)])
    assert retry.applied == 1
    assert "1" in mongo.documents
    assert "activity-event:1" in redis.values
