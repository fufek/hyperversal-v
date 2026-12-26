"""Read-only JPL Horizons ephemerides; never issues spacecraft commands."""
from datetime import datetime, timezone, timedelta
import json
import math
import urllib.parse
import urllib.request

API = "https://ssd.jpl.nasa.gov/api/horizons.api"
VOYAGERS = {"voyager1": "-31", "voyager2": "-32"}

def fetch_light_time(probe, epoch, *, opener=urllib.request.urlopen):
    """Return one-way geometric light time in seconds at an aware epoch."""
    if probe not in VOYAGERS:
        raise ValueError("unknown probe")
    if epoch.tzinfo is None or epoch.utcoffset() is None:
        raise ValueError("epoch must be timezone-aware")
    epoch = epoch.astimezone(timezone.utc)
    params = {
        "format": "json", "COMMAND": VOYAGERS[probe], "EPHEM_TYPE": "OBSERVER",
        "CENTER": "500@399", "START_TIME": epoch.strftime("%Y-%m-%d %H:%M:%S"),
        "STOP_TIME": (epoch + timedelta(minutes=2)).strftime("%Y-%m-%d %H:%M:%S"),
        "STEP_SIZE": "1 m", "QUANTITIES": "20", "CSV_FORMAT": "YES",
    }
    url = API + "?" + urllib.parse.urlencode(params)
    with opener(url, timeout=30) as response:
        payload = json.load(response)
    if "error" in payload:
        raise RuntimeError(payload["error"])
    body = payload["result"]
    lines = body.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()
    # QUANTITIES=20: delta (AU), deldot (km/s), one-way light time (minutes).
    fields = [x.strip() for x in lines[0].split(",")]
    light_minutes = float(fields[-2] if fields[-1] == "" else fields[-1])
    if not math.isfinite(light_minutes) or light_minutes <= 0:
        raise ValueError("invalid light time")
    return {"probe": probe, "epoch_utc": epoch.isoformat(), "one_way_seconds": light_minutes * 60, "source_url": url}
