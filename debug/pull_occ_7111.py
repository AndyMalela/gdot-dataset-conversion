"""Pull 7111 stop-bar presence T&A charts (train days only) for the zone-occupancy measurement (attempt 3 diagnosis)."""
import datetime as dt, sys, time, json
sys.path.insert(0, "tools/lanecheck"); sys.path.insert(0, "tools")
from PIL import Image
import tna_events
sp = json.load(open("atsc/sites/7111/split.json"))
DAYS = ["2026-08-31", "2026-09-04", "2026-09-11", "2026-09-15", "2026-09-17", "2026-09-23", "2026-09-29", "2026-10-06"]
TIMES = ["07:00", "10:00", "13:30", "17:00", "20:30", "23:00"]
for d in DAYS:
    assert sp["sets"]["train"]["from"] <= d <= sp["sets"]["train"]["to"] and d not in sp["holidays"]
for d in DAYS:
    for t in TIMES:
        st = dt.datetime.strptime(f"{d} {t}", "%Y-%m-%d %H:%M")
        for k in range(6):
            try:
                p = tna_events.fetch(7111, st)
                fs = sorted(p.glob("*.jpg"))
                ok = len(fs) == 7
                for f in fs:
                    try: Image.open(f).load()
                    except Exception: ok = False
                if ok: break
                for f in fs: f.unlink()
                p.rmdir()
            except Exception as e:
                print("err", d, t, e, flush=True)
            time.sleep(20 * (k + 1))
        print(d, t, "ok" if ok else "FAILED", flush=True)
