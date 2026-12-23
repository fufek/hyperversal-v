"""Small, provenance-aware synchronous IVOA TAP client."""
from __future__ import annotations
import hashlib
import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any

def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]

def parse_votable_tabledata(payload: bytes) -> list[dict[str, Any]]:
    root = ET.fromstring(payload)
    fields = [el.attrib.get("name") or el.attrib.get("ID") or f"col_{i}"
              for i, el in enumerate(x for x in root.iter() if _local(x.tag) == "FIELD")]
    rows = []
    for tr in root.iter():
        if _local(tr.tag) == "TR":
            cells = [cell.text for cell in tr if _local(cell.tag) == "TD"]
            rows.append({name: cells[i] if i < len(cells) else None for i, name in enumerate(fields)})
    if not fields and rows:
        raise ValueError("VOTable response contains rows but no FIELD definitions")
    if not rows and b"<STREAM" in payload.upper():
        raise ValueError("TAP returned binary VOTable; only TABLEDATA is supported")
    return rows

def query_tap(endpoint: str, adql: str, *, max_records: int = 100, timeout: int = 60, opener=None):
    statement = adql.strip()
    if not statement[:6].upper() == "SELECT" or ";" in statement:
        raise ValueError("only a single SELECT ADQL statement is accepted")
    if not 1 <= max_records <= 10000:
        raise ValueError("max_records must be between 1 and 10000")
    params = urllib.parse.urlencode({"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"votable",
                                     "MAXREC":str(max_records),"QUERY":statement}).encode("ascii")
    request = urllib.request.Request(endpoint, data=params, headers={
        "Content-Type":"application/x-www-form-urlencoded",
        "Accept":"application/x-votable+xml", "User-Agent":"HYPERVERSAL-astronomy/0.1"})
    with (opener or urllib.request.urlopen)(request, timeout=timeout) as response:
        payload = response.read()
        status = getattr(response, "status", 200)
        if status >= 400:
            raise RuntimeError(f"TAP service returned HTTP {status}")
    rows = parse_votable_tabledata(payload)
    return {"provider":endpoint,"query":statement,"retrieved_at":datetime.now(timezone.utc).isoformat(),
            "max_records":max_records,"record_count":len(rows),"truncated_possible":len(rows)>=max_records,
            "results":rows,"response_sha256":hashlib.sha256(payload).hexdigest()}

def emit_report(report, output=None):
    rendered=json.dumps(report,indent=2,sort_keys=True,ensure_ascii=False)
    if output:
        from pathlib import Path
        Path(output).write_text(rendered+"\n",encoding="utf-8")
    else:
        print(rendered)
