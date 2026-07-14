"""Bounded JSONL file selection and Spark DataFrame source reading."""
from __future__ import annotations
from pathlib import Path


def select_jsonl_files(input_path: Path, date: str | None = None) -> list[Path]:
    if input_path.is_file():
        return [input_path]
    if not input_path.exists():
        return []
    files = sorted(path for path in input_path.rglob("*.json") if path.is_file())
    return [path for path in files if date is None or path.name.startswith(date)]


def read_jsonl_text(spark, files: list[Path]):
    if not files:
        raise ValueError("At least one JSONL file is required")
    return spark.read.text([str(path.resolve()) for path in files])
