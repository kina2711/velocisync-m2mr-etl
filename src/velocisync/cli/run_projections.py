"""Run Kafka CDC records into the MongoDB and Redis serving projections."""

from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

from velocisync.projections.mongo_projection import MongoProjection
from velocisync.projections.redis_projection import RedisProjection
from velocisync.streaming.kafka_runner import run_kafka_consumer
from velocisync.streaming.projection_consumer import ProjectionConsumer, SqliteCheckpointStore


def _environment(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line and not line.lstrip().startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


def main() -> None:
    parser = argparse.ArgumentParser(description="Project Debezium CDC events into MongoDB and Redis.")
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--topic", default=None, help="Defaults to Debezium topic derived from MYSQL_DATABASE")
    parser.add_argument("--group-id", default="velocisync-projection-consumer")
    parser.add_argument("--checkpoint-db", type=Path, default=Path("var/cdc-checkpoints.db"))
    parser.add_argument("--max-messages", type=int, default=None, help="Use a positive number for a bounded smoke run")
    parser.add_argument("--batch-size", type=int, default=100, help="CDC records applied before one Kafka offset commit")
    args = parser.parse_args()
    values = _environment(args.env_file)
    topic = args.topic or f"velocisync.{values['MYSQL_DATABASE']}.canonical_activity_event"
    try:
        from pymongo import MongoClient
        import redis
    except ImportError as error:  # pragma: no cover - runtime guidance
        raise RuntimeError("Install runtime dependencies: python -m pip install -e '.[cdc,serving]'") from error

    args.checkpoint_db.parent.mkdir(parents=True, exist_ok=True)
    checkpoint_connection = sqlite3.connect(args.checkpoint_db)
    mongo_host = os.environ.get("MONGO_HOST", "localhost")
    redis_host = os.environ.get("REDIS_HOST", "localhost")
    kafka_bootstrap_servers = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    mongo_uri = (
        f"mongodb://{values['MONGO_INITDB_ROOT_USERNAME']}:{values['MONGO_INITDB_ROOT_PASSWORD']}"
        f"@{mongo_host}:27017/admin"
    )
    mongo_client = MongoClient(mongo_uri)
    redis_client = redis.Redis(host=redis_host, port=6379, password=values["REDIS_PASSWORD"], decode_responses=True)
    projections = [
        MongoProjection(mongo_client[values["MONGO_DATABASE"]]["activity_events"]),
        RedisProjection(redis_client),
    ]
    try:
        processed = run_kafka_consumer(
            bootstrap_servers=kafka_bootstrap_servers, topic=topic, group_id=args.group_id,
            consumer=ProjectionConsumer(SqliteCheckpointStore(checkpoint_connection), projections),
            max_messages=args.max_messages,
            batch_size=args.batch_size,
        )
        print(f"Kafka records observed: {processed}")
    finally:
        checkpoint_connection.close()
        mongo_client.close()
        redis_client.close()


if __name__ == "__main__":
    main()
