"""ESO official TAP archive adapter."""
import argparse
from .tap_client import emit_report,query_tap
ENDPOINT="https://archive.eso.org/tap_obs/sync"
def search(adql,*,max_records=100,timeout=60):
    r=query_tap(ENDPOINT,adql,max_records=max_records,timeout=timeout)
    r["archive"]="ESO"
    r["archive_documentation"]="https://www.eso.org/cms/eso-data/programmatic-access.html"
    return r
def main():
    parser=argparse.ArgumentParser(description="ESO TAP archive query")
    parser.add_argument("--adql",required=True)
    parser.add_argument("--max-records",type=int,default=100)
    parser.add_argument("--timeout",type=int,default=60)
    parser.add_argument("--output")
    a=parser.parse_args()
    emit_report(search(a.adql,max_records=a.max_records,timeout=a.timeout),a.output)
    return 0
if __name__=="__main__": raise SystemExit(main())
