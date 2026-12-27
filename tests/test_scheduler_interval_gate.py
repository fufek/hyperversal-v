from datetime import datetime, timedelta, timezone

from scripts.scheduler_interval_gate import MARKER_NAME, evaluate_gate


UTC = timezone.utc
NOW = datetime(2026, 12, 27, 12, 0, tzinfo=UTC)


def marker(created_at, expired=False):
    return {"name": MARKER_NAME, "created_at": created_at.isoformat(), "expired": expired}


def test_first_run_is_allowed_without_a_success_marker():
    assert evaluate_gate([], NOW) == (True, None, None)


def test_gate_stays_closed_one_second_before_72_hours():
    artifacts = [marker(NOW - timedelta(hours=72) + timedelta(seconds=1))]
    due, elapsed, _ = evaluate_gate(artifacts, NOW)
    assert due is False
    assert elapsed == 259199


def test_gate_opens_at_exactly_72_hours():
    artifacts = [marker(NOW - timedelta(hours=72))]
    due, elapsed, _ = evaluate_gate(artifacts, NOW)
    assert due is True
    assert elapsed == 259200


def test_gate_remains_open_after_72_hours():
    artifacts = [marker(NOW - timedelta(hours=80))]
    assert evaluate_gate(artifacts, NOW)[0] is True


def test_expired_markers_do_not_block_the_initial_run():
    artifacts = [marker(NOW - timedelta(hours=2), expired=True)]
    assert evaluate_gate(artifacts, NOW) == (True, None, None)


def test_newest_unexpired_marker_controls_the_interval():
    artifacts = [
        marker(NOW - timedelta(hours=100)),
        marker(NOW - timedelta(hours=20)),
        marker(NOW - timedelta(hours=1), expired=True),
    ]
    due, elapsed, timestamp = evaluate_gate(artifacts, NOW)
    assert due is False
    assert elapsed == 72000
    assert timestamp == (NOW - timedelta(hours=20)).isoformat()
