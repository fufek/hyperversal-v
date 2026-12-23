"""NASA MAST observation cone-search adapter."""
from __future__ import annotations
import argparse
import hashlib
import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ENDPOINT="https://mast.stsci.edu/api/v0/invoke"

def search_cone(ra: float, dec: float, radius: float=0.2, *, timeout: int=60, opener=None):
    if not 0 <= ra < 360: raise ValueError("RA must be in [0, 360) degrees")
    if not -90 <= dec <= 90: raise ValueError("Dec must be in [-90, 90] degrees")
    if not 0 < radius <= 10: raise ValueError("radius must be in (0, 10] degrees")
    payload={"service":"Mast.Caom.Cone","format":"json",
             "params":{"ra":ra,"dec":dec,"radius":radius}}
    body=urllib.parse.urlencode({"request":json.dumps(payload)}).encode("ascii")
    request=urllib.request.Request(ENDPOINT,data=body,headers={
        "Content-Type":"application/x-www-form-urlencoded","Accept":"application/json",
        "User-Agent":"HYPERVERSAL-astronomy/0.1"})
    with (opener or urllib.request.urlopen)(request,timeout=timeout) as response:
        raw=response.read()
        status=getattr(response,"status",200)
        if status>=400: raise RuntimeError(f"MAST returned HTTP {status}")
    data=json.loads(raw.decode("utf-8"))
    if data.get("status") not in (None,"COMPLETE"):
        raise RuntimeError("MAST query did not complete: "+str(data.get("status")))
    rows=data.get("data",[])
    return {"archive":"MAST","service":"Mast.Caom.Cone","endpoint":ENDPOINT,
            "query":payload["params"],"retrieved_at":datetime.now(timezone.utc).isoformat(),
            "record_count":len(rows),"results":rows,
            "response_sha256":hashlib.sha256(raw).hexdigest(),
            "archive_documentation":"https://mast.stsci.edu/api/v0/MastApiTutorial.html"}

def main():
    parser=argparse.ArgumentParser(description="Search MAST observations around an ICRS sky position")
    parser.add_argument("--ra",type=float,required=True,help="ICRS right ascension in degrees")
    parser.add_argument("--dec",type=float,required=True,help="ICRS declination in degrees")
    parser.add_argument("--radius",type=float,default=0.2,help="cone radius in degrees")
    parser.add_argument("--timeout",type=int,default=60)
    parser.add_argument("--output")
    args=parser.parse_args()
    report=search_cone(args.ra,args.dec,args.radius,timeout=args.timeout)
    rendered=json.dumps(report,indent=2,sort_keys=True,ensure_ascii=False)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(rendered+"\n",encoding="utf-8")
    else: print(rendered)
    return 0
if __name__=="__main__": raise SystemExit(main())
