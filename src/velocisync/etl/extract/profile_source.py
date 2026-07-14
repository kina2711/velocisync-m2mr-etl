"""Streaming profiler for GitHub Archive-style JSON Lines partitions.

The profiler deliberately keeps memory bounded. It uses HyperLogLog estimates for
large-cardinality identifiers rather than holding every event ID in a Python set.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable


TOP_LEVEL_FIELDS = ("id", "type", "actor", "repo", "payload", "public", "created_at", "org")
ACTOR_FIELDS = ("id", "login", "gravatar_id", "url", "avatar_url")
REPOSITORY_FIELDS = ("id", "name", "url")


class HyperLogLog:
    """Small deterministic cardinality estimator; precision=12 uses 4 KiB."""

    def __init__(self, precision: int = 12) -> None:
        if not 4 <= precision <= 16:
            raise ValueError("precision must be between 4 and 16")
        self.precision = precision
        self.registers = [0] * (1 << precision)

    def add(self, value: Any) -> None:
        digest = int.from_bytes(hashlib.blake2b(str(value).encode(), digest_size=8).digest(), "big")
        index = digest >> (64 - self.precision)
        remaining = (digest << self.precision) & ((1 << 64) - 1)
        rank = (64 - remaining.bit_length()) + 1 if remaining else (64 - self.precision) + 1
        self.registers[index] = max(self.registers[index], rank)

    def estimate(self) -> int:
        m = len(self.registers)
        alpha = 0.7213 / (1 + 1.079 / m)
        raw = alpha * m * m / sum(2.0 ** -register for register in self.registers)
        zeroes = self.registers.count(0)
        if raw <= 2.5 * m and zeroes:
            raw = m * math.log(m / zeroes)
        return round(raw)


@dataclass
class FieldStats:
    present: int = 0
    null: int = 0
    types: Counter[str] = field(default_factory=Counter)

    def observe(self, record: dict[str, Any], field_name: str) -> None:
        if field_name not in record:
            return
        self.present += 1
        value = record[field_name]
        if value is None:
            self.null += 1
        else:
            self.types[type(value).__name__] += 1

    def as_dict(self, total_rows: int) -> dict[str, Any]:
        return {
            "present_count": self.present,
            "missing_count": total_rows - self.present,
            "null_count": self.null,
            "non_null_types": dict(sorted(self.types.items())),
        }


@dataclass
class ProfileAccumulator:
    source_files: list[str] = field(default_factory=list)
    total_lines: int = 0
    valid_records: int = 0
    malformed_records: int = 0
    missing_event_id: int = 0
    missing_event_type: int = 0
    invalid_created_at: int = 0
    earliest_created_at: str | None = None
    latest_created_at: str | None = None
    top_level: dict[str, FieldStats] = field(default_factory=lambda: defaultdict(FieldStats))
    actor: dict[str, FieldStats] = field(default_factory=lambda: defaultdict(FieldStats))
    repository: dict[str, FieldStats] = field(default_factory=lambda: defaultdict(FieldStats))
    event_types: Counter[str] = field(default_factory=Counter)
    event_ids: HyperLogLog = field(default_factory=HyperLogLog)
    actor_ids: HyperLogLog = field(default_factory=HyperLogLog)
    repository_ids: HyperLogLog = field(default_factory=HyperLogLog)

    def observe(self, record: dict[str, Any]) -> None:
        self.valid_records += 1
        for name in TOP_LEVEL_FIELDS:
            self.top_level[name].observe(record, name)

        event_id = record.get("id")
        if event_id in (None, ""):
            self.missing_event_id += 1
        else:
            self.event_ids.add(event_id)

        event_type = record.get("type")
        if event_type in (None, ""):
            self.missing_event_type += 1
        else:
            self.event_types[str(event_type)] += 1

        self._observe_nested(record.get("actor"), self.actor, ACTOR_FIELDS, self.actor_ids)
        self._observe_nested(record.get("repo"), self.repository, REPOSITORY_FIELDS, self.repository_ids)
        self._observe_timestamp(record.get("created_at"))

    def _observe_nested(
        self,
        value: Any,
        stats: dict[str, FieldStats],
        fields: tuple[str, ...],
        cardinality: HyperLogLog,
    ) -> None:
        nested = value if isinstance(value, dict) else {}
        for name in fields:
            stats[name].observe(nested, name)
        identifier = nested.get("id")
        if identifier not in (None, ""):
            cardinality.add(identifier)

    def _observe_timestamp(self, value: Any) -> None:
        if not isinstance(value, str):
            self.invalid_created_at += 1
            return
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)
        except ValueError:
            self.invalid_created_at += 1
            return
        normalized = parsed.isoformat().replace("+00:00", "Z")
        self.earliest_created_at = min(self.earliest_created_at or normalized, normalized)
        self.latest_created_at = max(self.latest_created_at or normalized, normalized)

    def as_dict(self) -> dict[str, Any]:
        duplicate_estimate = max(0, self.valid_records - self.event_ids.estimate() - self.missing_event_id)
        return {
            "source_files": self.source_files,
            "source_file_count": len(self.source_files),
            "total_lines": self.total_lines,
            "valid_records": self.valid_records,
            "malformed_records": self.malformed_records,
            "valid_record_rate": _rate(self.valid_records, self.total_lines),
            "required_field_issues": {
                "missing_event_id": self.missing_event_id,
                "missing_event_type": self.missing_event_type,
                "invalid_created_at": self.invalid_created_at,
            },
            "created_at_range_utc": {"min": self.earliest_created_at, "max": self.latest_created_at},
            "cardinality_estimate": {
                "event_id": self.event_ids.estimate(),
                "actor_id": self.actor_ids.estimate(),
                "repository_id": self.repository_ids.estimate(),
                "possible_duplicate_event_id": duplicate_estimate,
                "method": "HyperLogLog precision 12; approximate, not proof of uniqueness",
            },
            "event_types": self.event_types.most_common(),
            "top_level_fields": {name: self.top_level[name].as_dict(self.valid_records) for name in TOP_LEVEL_FIELDS},
            "actor_fields": {name: self.actor[name].as_dict(self.valid_records) for name in ACTOR_FIELDS},
            "repository_fields": {name: self.repository[name].as_dict(self.valid_records) for name in REPOSITORY_FIELDS},
        }


def _rate(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 6) if denominator else None


def profile_files(paths: Iterable[Path]) -> dict[str, Any]:
    accumulator = ProfileAccumulator()
    for path in sorted(Path(item) for item in paths):
        accumulator.source_files.append(path.name)
        with path.open("r", encoding="utf-8", errors="replace") as source:
            for line in source:
                accumulator.total_lines += 1
                if not line.strip():
                    accumulator.malformed_records += 1
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    accumulator.malformed_records += 1
                    continue
                if not isinstance(record, dict):
                    accumulator.malformed_records += 1
                    continue
                accumulator.observe(record)
    return accumulator.as_dict()


def main() -> None:
    parser = argparse.ArgumentParser(description="Profile JSON Lines event files with bounded memory.")
    parser.add_argument("input", type=Path, help="JSON Lines file or directory")
    parser.add_argument("--output", type=Path, required=True, help="Output JSON report")
    args = parser.parse_args()
    files = [args.input] if args.input.is_file() else list(args.input.glob("*.json"))
    if not files:
        raise SystemExit(f"No JSON files found under {args.input}")
    report = profile_files(files)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
