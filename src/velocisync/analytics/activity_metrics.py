"""Governed daily activity metrics derived from canonical event records."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any, Iterable, Mapping


@dataclass(frozen=True)
class DailyActivityMetric:
    event_date: str
    event_volume: int
    active_actors: int
    active_repositories: int
    push_events: int
    pull_request_events: int
    issue_events: int


def compute_daily_activity_metrics(events: Iterable[Mapping[str, Any]]) -> list[DailyActivityMetric]:
    """Calculate daily metrics from accepted canonical events exactly once.

    `event_id` deduplication is defensive: canonical ingestion should already
    enforce it, but analytics must not inflate a KPI when a malformed extract
    repeats an event. Events explicitly marked non-accepted are excluded.
    """
    seen_event_ids: set[str] = set()
    aggregates: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"event_ids": set(), "actors": set(), "repositories": set(), "types": defaultdict(int)}
    )
    for event in events:
        if event.get("load_status", "accepted") != "accepted":
            continue
        event_id = event.get("event_id")
        if not isinstance(event_id, str) or event_id in seen_event_ids:
            continue
        event_date = _event_date(event.get("occurred_at"))
        actor_id = event.get("actor_id")
        repository_id = event.get("repository_id")
        event_type = event.get("event_type")
        if event_date is None or actor_id is None or repository_id is None or not isinstance(event_type, str):
            continue
        seen_event_ids.add(event_id)
        aggregate = aggregates[event_date]
        aggregate["event_ids"].add(event_id)
        aggregate["actors"].add(actor_id)
        aggregate["repositories"].add(repository_id)
        aggregate["types"][event_type] += 1

    return [
        DailyActivityMetric(
            event_date=event_date,
            event_volume=len(aggregate["event_ids"]),
            active_actors=len(aggregate["actors"]),
            active_repositories=len(aggregate["repositories"]),
            push_events=aggregate["types"]["PushEvent"],
            pull_request_events=aggregate["types"]["PullRequestEvent"],
            issue_events=aggregate["types"]["IssuesEvent"],
        )
        for event_date, aggregate in sorted(aggregates.items())
    ]


def metrics_as_dicts(events: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Convenience output for a BI extract or semantic-serving adapter."""
    return [asdict(metric) for metric in compute_daily_activity_metrics(events)]


def _event_date(value: Any) -> str | None:
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
        except ValueError:
            return None
    return None
