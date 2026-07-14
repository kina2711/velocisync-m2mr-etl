from pathlib import Path
from tempfile import TemporaryDirectory

from velocisync.etl.extract.source_reader import select_jsonl_files


def test_source_reader_discovers_nested_raw_partitions_by_date() -> None:
    with TemporaryDirectory(dir=Path.cwd()) as temporary_directory:
        root = Path(temporary_directory)
        source = root / "raw" / "github-archive"
        source.mkdir(parents=True)
        first = source / "2015-03-01-0.json"
        second = source / "2015-03-02-0.json"
        ignored = source / "README.txt"
        for path in (first, second, ignored):
            path.write_text("{}\n", encoding="utf-8")

        assert select_jsonl_files(root, "2015-03-01") == [first]
        assert select_jsonl_files(first) == [first]


def test_source_reader_returns_no_files_for_missing_input() -> None:
    assert select_jsonl_files(Path("path-that-does-not-exist")) == []
