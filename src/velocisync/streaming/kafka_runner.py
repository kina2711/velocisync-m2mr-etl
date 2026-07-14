"""Optional runtime adapter from Kafka to the tested projection consumer."""

from __future__ import annotations

import json
import time
from typing import Any

from velocisync.streaming.projection_consumer import ProjectionConsumer


def run_kafka_consumer(
    bootstrap_servers: str,
    topic: str,
    group_id: str,
    consumer: ProjectionConsumer,
    max_messages: int | None = None,
    batch_size: int = 100,
) -> int:
    """Consume Debezium records and checkpoint only after both projections apply.

    `kafka-python` is intentionally imported at runtime so unit tests stay
    dependency-free. Install the `cdc` optional dependency before invoking it.
    """
    try:
        from kafka import KafkaConsumer
    except ImportError as error:  # pragma: no cover - environment guidance
        raise RuntimeError("Install the CDC dependency: python -m pip install -e '.[cdc]'") from error

    kafka_consumer = KafkaConsumer(
        topic,
        bootstrap_servers=bootstrap_servers,
        group_id=group_id,
        enable_auto_commit=False,
        auto_offset_reset="earliest",
        consumer_timeout_ms=1000,
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
    )
    processed = 0
    pending: list[tuple[dict[str, Any], str, int, int]] = []
    started = time.monotonic()
    for record in kafka_consumer:
        pending.append((record.value, record.topic, record.partition, record.offset))
        if len(pending) < batch_size and (max_messages is None or processed + len(pending) < max_messages):
            continue
        outcome = consumer.consume(pending)
        if outcome.applied:
            kafka_consumer.commit()
        processed += len(pending); pending.clear()
        if max_messages is not None and processed >= max_messages:
            break
    if pending:
        outcome = consumer.consume(pending)
        if outcome.applied: kafka_consumer.commit()
        processed += len(pending)
    kafka_consumer.close()
    elapsed = max(time.monotonic() - started, 0.001)
    print(json.dumps({"projection_records": processed, "batch_size": batch_size, "records_per_second": round(processed / elapsed, 2)}))
    return processed
