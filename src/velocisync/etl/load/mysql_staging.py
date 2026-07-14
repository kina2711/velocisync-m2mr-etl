"""Write accepted events to MySQL staging and invoke the canonical merge."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Iterable

from velocisync.domain.entities import CanonicalActivityEvent


def connect_mysql():
    import pymysql

    return pymysql.connect(
        host=os.getenv("MYSQL_HOST", "mysql"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
        database=os.environ["MYSQL_DATABASE"],
        autocommit=False,
    )


def stage_and_merge(
    batch_run_id: str, events: Iterable[CanonicalActivityEvent]
) -> tuple[int, int]:
    rows = []
    for event in events:
        payload = json.dumps(
            event.raw_event, sort_keys=True, separators=(",", ":")
        )
        rows.append(
            (
                batch_run_id,
                event.event_id,
                event.event_type,
                event.occurred_at.replace(tzinfo=None),
                event.is_public,
                event.actor.actor_id,
                event.actor.login,
                event.actor.gravatar_id,
                event.actor.url,
                event.actor.avatar_url,
                event.repository.repository_id,
                event.repository.name,
                event.repository.url,
                payload,
                hashlib.sha256(payload.encode()).hexdigest(),
                event.source_partition,
                event.source_line_number,
                event.contract_version,
                datetime.now(timezone.utc).replace(tzinfo=None),
            )
        )
    if not rows:
        return 0, 0

    connection = connect_mysql()
    try:
        with connection.cursor() as cursor:
            cursor.executemany(
                """INSERT INTO spark_activity_event_staging (
                    batch_run_id, event_id, event_type, occurred_at, is_public,
                    actor_id, actor_login, actor_gravatar_id, actor_url,
                    actor_avatar_url, repository_id, repository_name,
                    repository_url, raw_event, payload_hash, source_partition,
                    source_line_number, contract_version, staged_at
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s
                ) ON DUPLICATE KEY UPDATE staged_at=VALUES(staged_at)""",
                rows,
            )
            staged_count = cursor.rowcount
            cursor.execute("CALL merge_spark_batch(%s)", (batch_run_id,))
            merged_count = cursor.rowcount
        connection.commit()
        return staged_count, merged_count
    finally:
        connection.close()
