import json
import os

import pytest

from hv5.core.control import (
    OwnerAuthorizationError, OwnerControl, StopActive,
)


def test_bootstrap_starts_stopped_and_token_is_not_stored_plaintext(tmp_path):
    control = OwnerControl(tmp_path / "control")
    token = control.bootstrap()
    assert control.status()["status"] == "STOPPED"
    assert token not in control.token_path.read_text()
    with pytest.raises(StopActive):
        control.assert_running()


def test_owner_can_resume_and_stop_with_audit_history(tmp_path):
    control = OwnerControl(tmp_path / "control")
    token = control.bootstrap()
    with pytest.raises(OwnerAuthorizationError):
        control.transition("RUNNING", token="wrong", reason="test")
    control.transition("RUNNING", token=token, reason="owner approved")
    control.assert_running()
    control.transition("STOPPED", token=token, reason="emergency stop")
    with pytest.raises(StopActive):
        control.assert_running()
    events = [json.loads(line) for line in control.audit_path.read_text().splitlines()]
    assert [event["action"] for event in events] == [
        "initialized", "control_transition", "control_transition"
    ]
    assert events[-1]["to"] == "STOPPED"


def test_bootstrap_cannot_replace_existing_owner_credentials(tmp_path):
    control = OwnerControl(tmp_path / "control")
    control.bootstrap()
    with pytest.raises(Exception, match="already initialized"):
        control.bootstrap()


def test_missing_or_corrupt_state_fails_closed(tmp_path):
    control = OwnerControl(tmp_path / "control")
    with pytest.raises(StopActive):
        control.assert_running()
    control.root.mkdir(parents=True)
    control.state_path.write_text("{broken")
    with pytest.raises(StopActive):
        control.assert_running()


def test_scheduler_checks_stop_before_submit_and_execution(tmp_path):
    from hv5.core.scheduler import BudgetScheduler

    control = OwnerControl(tmp_path / "control")
    token = control.bootstrap()
    scheduler = BudgetScheduler(2, control=control)
    with pytest.raises(StopActive):
        scheduler.submit("blocked", lambda: "must not run")
    control.transition("RUNNING", token=token, reason="test start")
    called = []
    scheduler.submit("one", lambda: called.append("ran") or 1)
    control.transition("STOPPED", token=token, reason="test stop")
    with pytest.raises(StopActive):
        scheduler.run_next()
    assert called == []
