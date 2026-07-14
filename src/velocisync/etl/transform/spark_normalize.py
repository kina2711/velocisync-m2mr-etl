"""Bridge Spark text rows to the canonical validation contract."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from velocisync.domain.entities import CanonicalActivityEvent, RejectedEvent
from velocisync.etl.transform.normalize_event import normalize_event


def normalize_spark_rows(rows: Iterator[Any], source_partition: str) -> Iterator[CanonicalActivityEvent | RejectedEvent]:
    for line_number, row in enumerate(rows, start=1):
        raw_line = row["value"]
        try:
            raw_event = json.loads(raw_line)
        except json.JSONDecodeError as error:
            yield RejectedEvent(
                source_partition,
                line_number,
                "MALFORMED_JSON",
                str(error),
                {"raw_line": raw_line},
            )
            continue
        if not isinstance(raw_event, dict):
            yield RejectedEvent(
                source_partition,
                line_number,
                "INVALID_JSON_OBJECT",
                "line must decode to an object",
                {"raw": raw_event},
            )
            continue
        yield normalize_event(raw_event, source_partition, line_number)
