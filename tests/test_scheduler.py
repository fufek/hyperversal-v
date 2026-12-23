import pytest

from hv5.core.scheduler import BudgetExceeded, BudgetScheduler


def test_fifo_order_and_results():
    scheduler = BudgetScheduler(2)
    scheduler.submit("first", lambda: 10)
    scheduler.submit("second", lambda: 20)
    results = scheduler.run_all()
    assert [(r.task_id, r.value) for r in results] == [("first", 10), ("second", 20)]
    assert scheduler.completed == 2


def test_budget_is_global_and_strict():
    scheduler = BudgetScheduler(1)
    scheduler.submit("one", lambda: 1)
    with pytest.raises(BudgetExceeded):
        scheduler.submit("two", lambda: 2)
    assert scheduler.submitted == 1
    assert scheduler.remaining == 0


def test_empty_scheduler():
    assert BudgetScheduler(0).run_next() is None
