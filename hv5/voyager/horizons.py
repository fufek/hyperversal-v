"""Read-only JPL Horizons geometric light time; no spacecraft commands."""
from datetime import timezone
import json
import math
import urllib.parse
import urllib.request

API = "https://ssd.jpl.nasa.gov/api/horizons.api"
VOYAGERS = {"voyager1": "-31", "voyager2": "-32"}

def fetch_light_time(probe, epoch, *, opener=urllib.request.urlopen):
    """Return geometric one-way light time in seconds at an aware epoch."""
    if probe not in VOYAGERS:
        raise ValueError("unknown probe")
    if epoch.tzinfo is None or epoch.utcoffset() is None:
        raise ValueError("epoch must be timezone-aware")
    epoch = epoch.astimezone(timezone.utc)
    params = {
        "format": "json", "COMMAND": VOYAGERS[probe], "MAKE_EPHEM": "YES",
        "EPHEM_TYPE": "VECTORS", "CENTER": "500@399",
        "TLIST": epoch.strftime("%Y-%m-%d %H:%M:%S"),
        "VEC_TABLE": "6", "VEC_CORR": "NONE", "OUT_UNITS": "KM-S",
        "CSV_FORMAT": "YES",
    }
    url = API + "?" + urllib.parse.urlencode(params)
    with opener(url, timeout=30) as response:
        payload = json.load(response)
    if "error" in payload:
        raise RuntimeError(payload["error"])
    body = payload["result"]
    lines = body.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()
    fields = [x.strip() for x in lines[0].split(",")]
    light_seconds = float(fields[2])
    if not math.isfinite(light_seconds) or light_seconds <= 0:
        raise ValueError("invalid light time")
    return {"probe": probe, "epoch_utc": epoch.isoformat(), "one_way_seconds": light_seconds, "source_url": url}
