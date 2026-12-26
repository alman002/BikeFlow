"""Check a separately re-run research experiment against the release reference."""
import json, math, sys
from pathlib import Path
reference,actual=[json.loads(Path(p).read_text()) for p in sys.argv[1:]]
for key in ("sha256","valid_trips","panel_departures","panel_rows","zero_station_hours","stations","busy_stations"):
    if actual[key]!=reference[key]:raise SystemExit(f"Mismatch in {key}")
for group in ("overall","busy"):
    for key,value in reference[group].items():
        if not math.isclose(actual[group][key],value,rel_tol=0,abs_tol=2e-4):raise SystemExit(f"Mismatch in {group}.{key}: {actual[group][key]} vs {value}")
print("PASS: checksum, invariants and held-out metrics match release tolerance.")
