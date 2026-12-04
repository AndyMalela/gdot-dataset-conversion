"""1-min T&A windows over daytime Collier-left (P3) greens, train days (7111 attempt-7 diagnosis)."""
import sys, datetime as dt, json, time
sys.path.insert(0, "atsc/sites/7111"); sys.path.insert(0, "tools/lanecheck"); sys.path.insert(0, "tools")
import tna_read
from exit_split import CACHE, DAYS, train_guard
from tna_fetch import fetch
from PIL import Image
train_guard(DAYS)
picked = []
for day in DAYS:
    for hh in ("10:00", "13:30", "17:00"):
        f = CACHE / f"7111_{day.replace('-', '')}_{hh.replace(':', '')}00_5m_p1234568" / "03.jpg"
        if not f.exists():
            continue
        r = tna_read.read(f)
        for a, b, s in r["phase_display"]:
            if s == "g" and 5 < a < 230:
                picked.append((day, hh, a)); break
print(len(picked), "greens", flush=True)
for day, hh, a in picked:
    st = dt.datetime.strptime(f"{day} {hh}", "%Y-%m-%d %H:%M") + dt.timedelta(seconds=int(a) - 3)
    for k in range(4):
        try:
            d = fetch(7111, st, 1, phases="3")
            fs = sorted(d.glob("*.jpg")); [Image.open(x).load() for x in fs]
            if fs: print(day, hh, st.time(), "ok", d.name, flush=True); break
        except Exception as e:
            print("retry", e, flush=True); time.sleep(20)
