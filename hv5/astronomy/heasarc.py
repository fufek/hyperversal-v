"""HEASARC official TAP archive adapter."""
import argparse
from .tap_client import emit_report, query_tap
ENDPOINT="https://heasarc.gsfc.nasa.gov/xamin/vo/tap/sync"
def search(adql, *, max_records=100, timeout=60):
    result=query_tap(ENDPOINT,adql,max_records=max_records,timeout=timeout)
    result["archive"]="HEASARC"
    result["archive_documentation"]="https://heasarc.gsfc.nasa.gov/docs/archive/vo/instructions.html"
    return result
def main():
    parser=argparse.ArgumentParser(description="HEASARC TAP archive query")
    parser.add_argument("--adql",required=True,help="single SELECT; inspect TAP_SCHEMA for table/column names")
    parser.add_argument("--max-records",type=int,default=100)
    parser.add_argument("--timeout",type=int,default=60)
    parser.add_argument("--output")
    args=parser.parse_args()
    emit_report(search(args.adql,max_records=args.max_records,timeout=args.timeout),args.output)
    return 0
if __name__=="__main__":
    raise SystemExit(main())
