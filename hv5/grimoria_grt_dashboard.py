"""Read-only GRT treasury and exchange dashboard snapshot (standard library only)."""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path
from typing import Any

from hv5.grimoria_service_exchange import GrimoriaServiceExchange
from hv5.grimoria_treasury import InternalTreasury, TREASURY_ACCOUNT, ISSUANCE_ACCOUNT


def snapshot(database: str | Path, *, history_limit: int = 50) -> dict[str, Any]:
    if isinstance(history_limit, bool) or not isinstance(history_limit, int) or not 1 <= history_limit <= 500:
        raise ValueError("history_limit must be between 1 and 500")
    path = str(database)
    ledger = InternalTreasury(path)
    exchange = GrimoriaServiceExchange(path)
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        balances = {row["account_id"]: int(row["balance"]) for row in db.execute(
            "SELECT account_id,SUM(delta) AS balance FROM postings GROUP BY account_id ORDER BY account_id"
        )}
        transactions = [dict(row) for row in db.execute(
            """SELECT t.transaction_id,t.transaction_type,t.amount,t.task_id,t.memo,
                      t.evidence_refs_json,t.approved_by,t.created_at,
                      GROUP_CONCAT(p.account_id || ':' || p.delta, '|') AS postings
               FROM transactions t JOIN postings p USING(transaction_id)
               GROUP BY t.transaction_id ORDER BY t.created_at DESC,t.transaction_id DESC LIMIT ?""",
            (history_limit,),
        )]
    return {
        "schema": "grimoria.grt_dashboard.v1",
        "unit": "internal_GRT",
        "external_value": False,
        "issuance_total": -balances.get(ISSUANCE_ACCOUNT, 0),
        "treasury_balance": balances.get(TREASURY_ACCOUNT, 0),
        "agent_balances": {k: v for k, v in balances.items()
                           if k not in (ISSUANCE_ACCOUNT, TREASURY_ACCOUNT)
                           and not k.startswith("escrow:")},
        "escrow_balances": {k: v for k, v in balances.items() if k.startswith("escrow:")},
        "all_balances": balances,
        "transactions": transactions,
        "open_orders": exchange.order_book(status="open"),
        "accepted_orders": exchange.order_book(status="accepted"),
        "exchange_audit": exchange.audit(),
        "ledger_audit": ledger.audit(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", help="Path to Grimoria SQLite ledger")
    parser.add_argument("--history-limit", type=int, default=50)
    parser.add_argument("--output", help="Optional JSON output file; stdout otherwise")
    args = parser.parse_args()
    result = snapshot(args.database, history_limit=args.history_limit)
    rendered = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
