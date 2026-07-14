from velocisync.analytics.activity_metrics import compute_daily_activity_metrics, metrics_as_dicts


def test_daily_metrics_deduplicate_events_and_exclude_rejected_rows() -> None:
    events = [
        {"event_id": "1", "event_type": "PushEvent", "occurred_at": "2015-03-01T00:00:00Z", "actor_id": 10, "repository_id": 100},
        {"event_id": "1", "event_type": "PushEvent", "occurred_at": "2015-03-01T00:00:00Z", "actor_id": 10, "repository_id": 100},
        {"event_id": "2", "event_type": "PullRequestEvent", "occurred_at": "2015-03-01T01:00:00Z", "actor_id": 11, "repository_id": 100},
        {"event_id": "3", "event_type": "IssuesEvent", "occurred_at": "2015-03-02T00:00:00Z", "actor_id": 11, "repository_id": 101},
        {"event_id": "4", "event_type": "PushEvent", "occurred_at": "2015-03-02T01:00:00Z", "actor_id": 12, "repository_id": 102, "load_status": "rejected"},
    ]

    metrics = compute_daily_activity_metrics(events)

    assert metrics[0].event_date == "2015-03-01"
    assert metrics[0].event_volume == 2
    assert metrics[0].active_actors == 2
    assert metrics[0].active_repositories == 1
    assert metrics[0].push_events == 1
    assert metrics[0].pull_request_events == 1
    assert metrics[1].event_date == "2015-03-02"
    assert metrics[1].event_volume == 1
    assert metrics[1].issue_events == 1


def test_invalid_analytics_inputs_do_not_create_metric_rows() -> None:
    events = [{"event_id": "bad", "event_type": "PushEvent", "occurred_at": "not-a-time", "actor_id": 1, "repository_id": 2}]

    assert metrics_as_dicts(events) == []
