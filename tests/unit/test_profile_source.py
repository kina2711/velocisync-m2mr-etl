from pathlib import Path
from tempfile import TemporaryDirectory

from velocisync.etl.extract.profile_source import profile_files


def test_profile_accounts_for_valid_malformed_and_missing_fields() -> None:
    with TemporaryDirectory(dir=Path.cwd()) as temporary_directory:
        source = Path(temporary_directory) / "events.json"
        source.write_text(
            "\n".join(
                [
                    '{"id":"1","type":"PushEvent","actor":{"id":10,"login":"a"},"repo":{"id":20,"name":"r"},"created_at":"2015-03-01T00:00:00Z"}',
                    '{"id":"2","type":"WatchEvent","actor":{"id":11},"repo":{"id":20},"created_at":"2015-03-01T01:00:00Z"}',
                    '{"type":"PushEvent","created_at":"not-a-date"}',
                    'not-json',
                ]
            ),
            encoding="utf-8",
        )
        report = profile_files([source])

    assert report["total_lines"] == 4
    assert report["valid_records"] == 3
    assert report["malformed_records"] == 1
    assert report["required_field_issues"]["missing_event_id"] == 1
    assert report["required_field_issues"]["invalid_created_at"] == 1
    assert dict(report["event_types"])["PushEvent"] == 2


def test_profile_reports_exact_range_for_valid_timestamps() -> None:
    with TemporaryDirectory(dir=Path.cwd()) as temporary_directory:
        source = Path(temporary_directory) / "events.json"
        source.write_text(
            '{"id":"1","type":"PushEvent","created_at":"2015-03-01T01:00:00Z"}\n'
            '{"id":"2","type":"PushEvent","created_at":"2015-03-01T00:00:00Z"}\n',
            encoding="utf-8",
        )
        report = profile_files([source])

    assert report["created_at_range_utc"] == {
        "min": "2015-03-01T00:00:00Z",
        "max": "2015-03-01T01:00:00Z",
    }
