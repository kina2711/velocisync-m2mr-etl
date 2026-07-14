-- MySQL 8.0+ canonical schema.
CREATE TABLE IF NOT EXISTS actor (
    actor_id BIGINT PRIMARY KEY,
    login VARCHAR(255) NOT NULL,
    gravatar_id VARCHAR(255) NOT NULL DEFAULT '',
    url VARCHAR(1024) NOT NULL DEFAULT '',
    avatar_url VARCHAR(2048) NOT NULL DEFAULT '',
    first_seen_at DATETIME(6) NOT NULL,
    last_seen_at DATETIME(6) NOT NULL
);

CREATE TABLE IF NOT EXISTS repository (
    repository_id BIGINT PRIMARY KEY,
    name VARCHAR(512) NOT NULL,
    url VARCHAR(1024) NOT NULL DEFAULT '',
    first_seen_at DATETIME(6) NOT NULL,
    last_seen_at DATETIME(6) NOT NULL
);

CREATE TABLE IF NOT EXISTS canonical_activity_event (
    event_id VARCHAR(128) PRIMARY KEY,
    event_type VARCHAR(128) NOT NULL,
    occurred_at DATETIME(6) NOT NULL,
    is_public BOOLEAN NOT NULL,
    actor_id BIGINT NOT NULL,
    repository_id BIGINT NOT NULL,
    raw_event JSON NOT NULL,
    payload_hash CHAR(64) NOT NULL,
    source_partition VARCHAR(255) NOT NULL,
    source_line_number BIGINT NOT NULL,
    contract_version VARCHAR(64) NOT NULL,
    ingested_at DATETIME(6) NOT NULL,
    CONSTRAINT fk_event_actor FOREIGN KEY (actor_id) REFERENCES actor(actor_id),
    CONSTRAINT fk_event_repository FOREIGN KEY (repository_id) REFERENCES repository(repository_id),
    INDEX ix_event_occurred_at (occurred_at),
    INDEX ix_event_type_occurred_at (event_type, occurred_at),
    INDEX ix_event_repository_occurred_at (repository_id, occurred_at)
);
