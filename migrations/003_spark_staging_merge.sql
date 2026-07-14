-- Spark lands validated rows here before a database-side canonical merge.
CREATE TABLE IF NOT EXISTS spark_activity_event_staging (
    batch_run_id CHAR(36) NOT NULL,
    event_id VARCHAR(128) NOT NULL,
    event_type VARCHAR(128) NOT NULL,
    occurred_at DATETIME(6) NOT NULL,
    is_public BOOLEAN NOT NULL,
    actor_id BIGINT NOT NULL,
    actor_login VARCHAR(255) NOT NULL,
    actor_gravatar_id VARCHAR(255) NOT NULL DEFAULT '',
    actor_url VARCHAR(1024) NOT NULL DEFAULT '',
    actor_avatar_url VARCHAR(2048) NOT NULL DEFAULT '',
    repository_id BIGINT NOT NULL,
    repository_name VARCHAR(512) NOT NULL,
    repository_url VARCHAR(1024) NOT NULL DEFAULT '',
    raw_event JSON NOT NULL,
    payload_hash CHAR(64) NOT NULL,
    source_partition VARCHAR(1024) NOT NULL,
    source_line_number BIGINT NOT NULL,
    contract_version VARCHAR(64) NOT NULL,
    staged_at DATETIME(6) NOT NULL,
    PRIMARY KEY (batch_run_id, event_id),
    INDEX ix_spark_stage_event (event_id),
    INDEX ix_spark_stage_batch (batch_run_id)
);

DELIMITER //
CREATE PROCEDURE merge_spark_batch(IN p_batch_run_id CHAR(36))
BEGIN
    INSERT INTO actor (actor_id, login, gravatar_id, url, avatar_url, first_seen_at, last_seen_at)
    SELECT actor_id, actor_login, actor_gravatar_id, actor_url, actor_avatar_url, staged_at, staged_at
    FROM spark_activity_event_staging WHERE batch_run_id = p_batch_run_id
    ON DUPLICATE KEY UPDATE login=VALUES(login), gravatar_id=VALUES(gravatar_id), url=VALUES(url), avatar_url=VALUES(avatar_url), last_seen_at=VALUES(last_seen_at);

    INSERT INTO repository (repository_id, name, url, first_seen_at, last_seen_at)
    SELECT repository_id, repository_name, repository_url, staged_at, staged_at
    FROM spark_activity_event_staging WHERE batch_run_id = p_batch_run_id
    ON DUPLICATE KEY UPDATE name=VALUES(name), url=VALUES(url), last_seen_at=VALUES(last_seen_at);

    INSERT IGNORE INTO canonical_activity_event (event_id,event_type,occurred_at,is_public,actor_id,repository_id,raw_event,payload_hash,source_partition,source_line_number,contract_version,ingested_at)
    SELECT event_id,event_type,occurred_at,is_public,actor_id,repository_id,raw_event,payload_hash,source_partition,source_line_number,contract_version,staged_at
    FROM spark_activity_event_staging WHERE batch_run_id = p_batch_run_id;
END //
DELIMITER ;
