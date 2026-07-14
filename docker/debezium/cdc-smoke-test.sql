-- Local-only smoke event. It proves MySQL binlog → Debezium → Kafka.
INSERT INTO actor (actor_id, login, gravatar_id, url, avatar_url, first_seen_at, last_seen_at)
VALUES (900000001, 'velocisync-smoke', '', '', '', UTC_TIMESTAMP(6), UTC_TIMESTAMP(6))
ON DUPLICATE KEY UPDATE login = VALUES(login), last_seen_at = VALUES(last_seen_at);

INSERT INTO repository (repository_id, name, url, first_seen_at, last_seen_at)
VALUES (900000001, 'velocisync/smoke-test', '', UTC_TIMESTAMP(6), UTC_TIMESTAMP(6))
ON DUPLICATE KEY UPDATE name = VALUES(name), last_seen_at = VALUES(last_seen_at);

INSERT INTO canonical_activity_event (
    event_id, event_type, occurred_at, is_public, actor_id, repository_id,
    raw_event, payload_hash, source_partition, source_line_number, contract_version, ingested_at
) VALUES (
    'smoke-001', 'PushEvent', UTC_TIMESTAMP(6), TRUE, 900000001, 900000001,
    JSON_OBJECT('id', 'smoke-001', 'type', 'PushEvent'),
    SHA2('velocisync-smoke-001', 256), 'cdc-smoke-test.sql', 1, 'activity-event-v1', UTC_TIMESTAMP(6)
)
ON DUPLICATE KEY UPDATE event_type = VALUES(event_type), ingested_at = VALUES(ingested_at);
