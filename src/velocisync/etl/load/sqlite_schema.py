"""Local SQLite schema for replay-safe batch learning and integration tests."""

from __future__ import annotations

import sqlite3


def initialize_sqlite(connection: sqlite3.Connection) -> None:
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS actor (
          actor_id INTEGER PRIMARY KEY, login TEXT NOT NULL, gravatar_id TEXT NOT NULL, url TEXT NOT NULL,
          avatar_url TEXT NOT NULL, first_seen_at TEXT NOT NULL, last_seen_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS repository (
          repository_id INTEGER PRIMARY KEY, name TEXT NOT NULL, url TEXT NOT NULL,
          first_seen_at TEXT NOT NULL, last_seen_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS canonical_activity_event (
          event_id TEXT PRIMARY KEY, event_type TEXT NOT NULL, occurred_at TEXT NOT NULL, is_public INTEGER NOT NULL,
          actor_id INTEGER NOT NULL, repository_id INTEGER NOT NULL, raw_event TEXT NOT NULL, payload_hash TEXT NOT NULL,
          source_partition TEXT NOT NULL, source_line_number INTEGER NOT NULL, contract_version TEXT NOT NULL, ingested_at TEXT NOT NULL,
          FOREIGN KEY(actor_id) REFERENCES actor(actor_id), FOREIGN KEY(repository_id) REFERENCES repository(repository_id)
        );
        CREATE INDEX IF NOT EXISTS ix_event_partition ON canonical_activity_event(source_partition);
        CREATE TABLE IF NOT EXISTS rejected_event (
          rejection_id TEXT PRIMARY KEY, source_partition TEXT NOT NULL, source_line_number INTEGER NOT NULL,
          reason_code TEXT NOT NULL, reason_detail TEXT NOT NULL, raw_event TEXT NOT NULL, rejected_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS load_audit (
          load_id TEXT PRIMARY KEY, source_partition TEXT NOT NULL, started_at TEXT NOT NULL, completed_at TEXT NOT NULL,
          source_count INTEGER NOT NULL, valid_count INTEGER NOT NULL, inserted_count INTEGER NOT NULL,
          duplicate_count INTEGER NOT NULL, rejected_count INTEGER NOT NULL, status TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reconciliation_result (
          reconciliation_id TEXT PRIMARY KEY, source_partition TEXT NOT NULL, target_name TEXT NOT NULL,
          expected_count INTEGER NOT NULL, target_count INTEGER NOT NULL, expected_checksum TEXT NOT NULL,
          target_checksum TEXT NOT NULL, status TEXT NOT NULL, reason TEXT NOT NULL, compared_at TEXT NOT NULL
        );
        """
    )
    connection.commit()
