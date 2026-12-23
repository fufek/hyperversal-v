"""Small, provenance-aware synchronous IVOA TAP client."""
from __future__ import annotations
import hashlib, json, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone

def _local(tag): return tag.rsplit("}",1)[-1]
def parse_votable_tabledata(payload):
    root=ET.fromstring(payload)
    fields=[e.attrib.get("name") or e.attrib.get("ID") or f"col_{i}" for i,e in enumerate(x for x in root.iter() if _local(x.tag)=="FIELD")]
    rows=[]
    for tr in root.iter():
        if _local(tr.tag)=="TR":
            cells=[c.text for c in tr if _local(c.tag)=="TD"]
            rows.append({n:cells[i] if i<len(cells) else None for i,n in enumerate(fields)})
    if not fields and rows: raise ValueError("VOTable response contains rows but no FIELD definitions")
    if not rows and b"<STREAM" in payload.upper(): raise ValueError("Binary VOTable is not supported by this parser")
    return rows
def query_tap(endpoint,adql,*,max_records=100,timeout=60,opener=None):
    sql=adql.strip()
    if not sql[:6].upper()=="SELECT" or ";" in sql: raise ValueError("only a single SELECT ADQL statement is accepted")
    if not 1<=max_records<=10000: raise ValueError("max_records must be between 1 and 10000")
    body=urllib.parse.urlencode({"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"votable","MAXREC":str(max_records),"QUERY":sql}).encode("ascii")
    req=urllib.request.Request(endpoint,data=body,headers={"Content-Type":"application/x-www-form-urlencoded","Accept":"application/x-votable+xml","User-Agent":"HYPERVERSAL-astronomy/0.1"})
    with (opener or urllib.request.urlopen)(req,timeout=timeout) as response:
        payload=response.read()
        if getattr(response,"status",200)>=400: raise RuntimeError("TAP HTTP error")
    rows=parse_votable_tabledata(payload)
    return {"provider":endpoint,"query":sql,"retrieved_at":datetime.now(timezone.utc).isoformat(),"max_records":max_records,"record_count":len(rows),"truncated_possible":len(rows)>=max_records,"results":rows,"response_sha256":hashlib.sha256(payload).hexdigest()}
def emit_report(report,output=None):
    rendered=json.dumps(report,indent=2,sort_keys=True,ensure_ascii=False)
    if output:
        from pathlib import Path
        Path(output).write_text(rendered+"\n",encoding="utf-8")
    else: print(rendered)
