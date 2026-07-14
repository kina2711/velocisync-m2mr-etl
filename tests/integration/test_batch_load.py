import sqlite3
from pathlib import Path

from velocisync.etl.load.jsonl_loader import load_partition
from velocisync.etl.load.sqlite_schema import initialize_sqlite


FIXTURE = Path(__file__).parents[1] / "fixtures" / "events_valid_duplicate_malformed.jsonl"


def test_batch_load_accounts_for_all_records_and_is_replay_safe() -> None:
    connection = sqlite3.connect(":memory:")
    initialize_sqlite(connection)

    first = load_partition(connection, FIXTURE)
    assert first.audit.source_count == 5
    assert first.audit.inserted_count == 2
    assert first.audit.duplicate_count == 1
    assert first.audit.rejected_count == 2
    assert first.audit.accounting_count == 5
    assert first.reconciliation.status == "pass"
    assert connection.execute("SELECT COUNT(*) FROM canonical_activity_event").fetchone()[0] == 2

    replay = load_partition(connection, FIXTURE)
    assert replay.audit.inserted_count == 0
    assert replay.audit.duplicate_count == 3
    assert replay.audit.rejected_count == 2
    assert replay.reconciliation.status == "pass"
    assert connection.execute("SELECT COUNT(*) FROM canonical_activity_event").fetchone()[0] == 2
    assert connection.execute("SELECT COUNT(*) FROM rejected_event").fetchone()[0] == 4
