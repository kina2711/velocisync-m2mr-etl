"""Run the Spark JSONL backfill through MySQL staging and canonical merge."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from uuid import uuid4

from velocisync.domain.entities import RejectedEvent
from velocisync.etl.extract.source_reader import read_jsonl_text, select_jsonl_files
from velocisync.etl.load.mysql_staging import stage_and_merge
from velocisync.etl.transform.spark_normalize import normalize_spark_rows
from velocisync.spark.session import create_spark_session


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Backfill GitHub Archive JSONL into canonical MySQL tables."
    )
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--date")
    parser.add_argument("--batch-run-id", default=str(uuid4()))
    parser.add_argument("--master", default="local[*]")
    return parser.parse_args()


def main() -> None:
    args = _arguments()
    files = select_jsonl_files(args.input, args.date)
    if not files:
        print(json.dumps({"batch_run_id": args.batch_run_id, "status": "EMPTY"}))
        return

    spark = create_spark_session(args.master)
    try:
        accepted_events = []
        rejected_count = 0
        source_partition = ",".join(path.name for path in files)
        rows = read_jsonl_text(spark, files).toLocalIterator()
        for record in normalize_spark_rows(rows, source_partition):
            if isinstance(record, RejectedEvent):
                rejected_count += 1
            else:
                accepted_events.append(record)

        staged_count, merged_count = stage_and_merge(
            args.batch_run_id, accepted_events
        )
        print(
            json.dumps(
                {
                    "batch_run_id": args.batch_run_id,
                    "source_file_count": len(files),
                    "accepted_count": len(accepted_events),
                    "rejected_count": rejected_count,
                    "staged_count": staged_count,
                    "merge_affected_rows": merged_count,
                    "status": "SUCCEEDED",
                },
                sort_keys=True,
            )
        )
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
