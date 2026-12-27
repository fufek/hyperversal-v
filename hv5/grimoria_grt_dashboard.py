"""Read-only GRT treasury and exchange dashboard snapshot (standard library only)."""
from __future__ import annotations

import argparse
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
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


DASHBOARD_HTML = """<!doctype html>
<html lang="pl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Grimoria · Panel GRT</title>
<style>
:root{color-scheme:dark;font:16px system-ui;background:#10151d;color:#e8edf4}
body{max-width:1100px;margin:2rem auto;padding:0 1rem}h1{font-size:1.7rem}
small,.muted{color:#9eacbd}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:1rem}
section{background:#1b2532;border:1px solid #344254;border-radius:12px;padding:1rem;margin:1rem 0}
.metric{font-size:1.8rem;font-weight:700}table{width:100%;border-collapse:collapse;font-size:.9rem}
td,th{text-align:left;padding:.55rem;border-bottom:1px solid #344254;overflow-wrap:anywhere}
button{background:#304b68;color:white;border:0;border-radius:8px;padding:.6rem 1rem;cursor:pointer}
#err{color:#ff9b9b}
</style>
<h1>Grimoria · Panel GRT</h1><p class="muted">Wewnętrzna księga rozliczeniowa · bez wartości zewnętrznej</p>
<button onclick="refresh()">Odśwież</button> <small id="updated">Ładowanie…</small><p id="err"></p>
<div class="grid">
<section><small>Wspólny skarbiec</small><div class="metric" id="treasury">—</div></section>
<section><small>Łączna emisja w księdze</small><div class="metric" id="issued">—</div></section>
<section><small>Otwarte oferty</small><div class="metric" id="open">—</div></section>
<section><small>Escrow</small><div class="metric" id="escrow">—</div></section></div>
<section><h2>Salda agentów</h2><table><thead><tr><th>Konto</th><th>Saldo GRT</th></tr></thead><tbody id="agents"></tbody></table></section>
<section><h2>Oferty giełdy</h2><table><thead><tr><th>ID</th><th>Tytuł</th><th>Wykonawca</th><th>Nagroda</th><th>Status</th></tr></thead><tbody id="orders"></tbody></table></section>
<section><h2>Ostatnie transakcje</h2><table><thead><tr><th>ID</th><th>Typ</th><th>Kwota</th><th>Zadanie</th><th>Data</th></tr></thead><tbody id="tx"></tbody></table></section>
<section><h2>Kontrola księgi</h2><pre id="audit"></pre></section>
<script>
const el=id=>document.getElementById(id),fmt=n=>Number(n||0).toLocaleString("pl-PL");
function cell(row,value){const td=document.createElement("td");td.textContent=value??"";row.appendChild(td)}
async function refresh(){try{const r=await fetch("/api/snapshot",{cache:"no-store"});if(!r.ok)throw Error("HTTP "+r.status);const d=await r.json();
el("treasury").textContent=fmt(d.treasury_balance)+" GRT";el("issued").textContent=fmt(d.issuance_total)+" GRT";
el("open").textContent=fmt(d.open_orders.length);el("escrow").textContent=fmt(Object.values(d.escrow_balances).reduce((a,b)=>a+b,0))+" GRT";
for(const [id,rows] of [["agents",Object.entries(d.agent_balances)],["orders",d.open_orders.concat(d.accepted_orders)],["tx",d.transactions]]){const body=el(id);body.replaceChildren();for(const item of rows){const tr=document.createElement("tr");if(id==="agents"){cell(tr,item[0]);cell(tr,fmt(item[1]));}else if(id==="orders"){cell(tr,item.order_id);cell(tr,item.title);cell(tr,item.provider_id||"—");cell(tr,fmt(item.bounty));cell(tr,item.status);}else{cell(tr,item.transaction_id);cell(tr,item.transaction_type);cell(tr,fmt(item.amount));cell(tr,item.task_id);cell(tr,item.created_at);}body.appendChild(tr);}}
el("audit").textContent=JSON.stringify({ledger:d.ledger_audit,exchange:d.exchange_audit},null,2);el("updated").textContent="Odświeżono: "+new Date().toLocaleTimeString();el("err").textContent="";
}catch(e){el("err").textContent="Nie udało się odczytać księgi: "+e.message;}}
refresh();setInterval(refresh,15000);
</script></html>"""


def serve(database: str | Path, *, host: str = "127.0.0.1",
          port: int = 8765, history_limit: int = 50) -> None:
    if host not in ("127.0.0.1", "::1", "localhost"):
        raise ValueError("dashboard is loopback-only; do not expose the ledger over a network")
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                payload, content_type = DASHBOARD_HTML.encode("utf-8"), "text/html; charset=utf-8"
            elif self.path == "/api/snapshot":
                payload = (json.dumps(snapshot(database, history_limit=history_limit),
                                       ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
                content_type = "application/json; charset=utf-8"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, fmt, *args):
            return

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Grimoria GRT dashboard: http://{host}:{server.server_port}/")
    server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", help="Path to Grimoria SQLite ledger")
    parser.add_argument("--history-limit", type=int, default=50)
    parser.add_argument("--output", help="Optional JSON output file; stdout otherwise")
    parser.add_argument("--serve", action="store_true", help="Serve a live loopback-only web dashboard")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if args.serve:
        serve(args.database, host=args.host, port=args.port, history_limit=args.history_limit)
        return
    result = snapshot(args.database, history_limit=args.history_limit)
    rendered = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
