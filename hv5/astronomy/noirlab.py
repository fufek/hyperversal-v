"""NSF NOIRLab Astro Data Archive metadata query adapter."""
from __future__ import annotations
import argparse
import json
from datetime import datetime, timezone
from typing import Any

def _json_value(value: Any):
    if hasattr(value,"item"):
        try: return value.item()
        except (ValueError,TypeError): pass
    if value is None or isinstance(value,(str,int,float,bool)): return value
    return str(value)

def search_metadata(field: str, contains: str, *, limit: int=100):
    if not field or not field.replace("_","").isalnum():
        raise ValueError("field must be a simple archive field name")
    if not contains.strip(): raise ValueError("contains cannot be empty")
    if not 1<=limit<=10000: raise ValueError("limit must be between 1 and 10000")
    try:
        from astroquery.noirlab import NOIRLab
    except ImportError as exc:
        raise RuntimeError("Install NOIRLab support with: python -m pip install -e '.[noirlab]'") from exc
    fields=["md5sum","archive_filename","original_filename","instrument","proc_type"]
    qspec={"outfields":fields,"search":[[field,contains,"contains"]]}
    table=NOIRLab.query_metadata(qspec,limit=limit,cache=False)
    names=list(getattr(table,"colnames",[]))
    rows=[]
    for row in table:
        rows.append({name:_json_value(row[name]) for name in names})
    return {"archive":"NSF NOIRLab Astro Data Archive",
            "endpoint":"https://astroarchive.noirlab.edu",
            "query":qspec,"retrieved_at":datetime.now(timezone.utc).isoformat(),
            "record_count":len(rows),"truncated_possible":len(rows)>=limit,
            "results":rows,
            "archive_documentation":"https://docs.astropy.org/projects/astroquery/en/stable/noirlab/noirlab.html"}

def main():
    parser=argparse.ArgumentParser(description="Search public NOIRLab Astro Data Archive metadata")
    parser.add_argument("--field",default="object",help="archive metadata field (default: object)")
    parser.add_argument("--contains",required=True,help="substring to search")
    parser.add_argument("--limit",type=int,default=100)
    parser.add_argument("--output")
    args=parser.parse_args()
    report=search_metadata(args.field,args.contains,limit=args.limit)
    rendered=json.dumps(report,indent=2,sort_keys=True,ensure_ascii=False)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(rendered+"\n",encoding="utf-8")
    else: print(rendered)
    return 0
if __name__=="__main__": raise SystemExit(main())
