CREATE TABLE IF NOT EXISTS spark_batch_run (
    batch_run_id CHAR(36) PRIMARY KEY,
    input_selector VARCHAR(2048) NOT NULL,
    source_file_count INT NOT NULL,
    spark_master VARCHAR(255) NOT NULL,
    started_at DATETIME(6) NOT NULL,
    completed_at DATETIME(6) NOT NULL,
    source_count BIGINT NOT NULL,
    accepted_count BIGINT NOT NULL,
    inserted_count BIGINT NOT NULL,
    duplicate_count BIGINT NOT NULL,
    rejected_count BIGINT NOT NULL,
    conflict_count BIGINT NOT NULL,
    status VARCHAR(32) NOT NULL,
    error_summary TEXT NULL
);

CREATE TABLE IF NOT EXISTS spark_rejected_event (
    rejection_id CHAR(36) PRIMARY KEY,
    batch_run_id CHAR(36) NOT NULL,
    source_partition VARCHAR(1024) NOT NULL,
    source_line_number BIGINT NOT NULL,
    reason_code VARCHAR(128) NOT NULL,
    reason_detail TEXT NOT NULL,
    raw_event JSON NOT NULL,
    rejected_at DATETIME(6) NOT NULL,
    CONSTRAINT fk_spark_reject_run FOREIGN KEY (batch_run_id) REFERENCES spark_batch_run(batch_run_id),
    INDEX ix_spark_rejected_event_run (batch_run_id)
);
