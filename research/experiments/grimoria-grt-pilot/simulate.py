"""Deterministic GRT pilot: isolated database, no real issuance or monetary exchange."""
import argparse
import json
import sqlite3
import tempfile
from pathlib import Path

from hv5.grimoria_agent_economy import GrimoriaAgentEconomy
from hv5.grimoria_treasury import TREASURY_ACCOUNT, ISSUANCE_ACCOUNT, LedgerError


def simulate():
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "pilot.sqlite"
        economy = GrimoriaAgentEconomy(db)
        economy.create_task(task_id="SIM-001", title="Verify synthetic research record", created_by="human:sim-owner")
        economy.assign_task(task_id="SIM-001", agent_id="agent:sim-researcher", assigned_by="human:sim-owner")
        economy.submit_for_review(submission_id="SIM-SUB-001", task_id="SIM-001", agent_id="agent:sim-researcher", evidence_refs=["synthetic:fixture-001"])
        economy.review_submission(submission_id="SIM-SUB-001", reviewer_id="agent:sim-reviewer", decision="accepted", rationale="Synthetic evidence matches the fixture.")
        tx = economy.approve_reward(submission_id="SIM-SUB-001", amount=100, approved_by="human:sim-owner")
        economy.ledger.transfer(from_agent="agent:sim-researcher", to_agent="agent:sim-reviewer", amount=20, idempotency_key="sim-transfer", task_id="SIM-001", memo="Synthetic review service")
        economy.ledger.contribute_to_treasury(from_agent="agent:sim-researcher", amount=30, idempotency_key="sim-common", task_id="SIM-001", memo="Synthetic shared contribution")
        economy.ledger.contribute_to_treasury(from_agent="agent:sim-reviewer", amount=5, idempotency_key="sim-reviewer-common", task_id="SIM-001", memo="Synthetic shared contribution")
        blocked = False
        try:
            economy.ledger.transfer(from_agent="agent:sim-reviewer", to_agent="agent:sim-researcher", amount=100, idempotency_key="sim-overdraft", task_id="SIM-001", memo="Must fail")
        except LedgerError:
            blocked = True
        audit = economy.ledger.audit()
        balances = economy.ledger.balances()
        assert blocked and not audit["unbalanced_transactions"]
        assert sum(balances.values()) == 0
        assert balances[TREASURY_ACCOUNT] == 35
        assert balances[ISSUANCE_ACCOUNT] == -100
        assert balances["agent:sim-researcher"] == 50
        assert balances["agent:sim-reviewer"] == 15
        with sqlite3.connect(db) as con:
            postings = [dict(zip(("transaction_id", "account", "delta"), row)) for row in con.execute(
                "SELECT transaction_id, account_id, delta FROM postings ORDER BY posting_id")]
        return {"mode": "isolated_simulation", "real_issuance": 0, "external_value": False,
                "simulated_issuance_grt": 100, "transaction_id": tx,
                "balances": balances, "postings": postings, "audit": audit,
                "overdraft_rejected": blocked,
                "exchange": {"status": "not_implemented", "currency_pair": None,
                             "price": None, "volume": 0},
                "interpretation": "Internal units only. No cash, crypto, market price, or redemption."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(simulate(), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    print(result, end="")
