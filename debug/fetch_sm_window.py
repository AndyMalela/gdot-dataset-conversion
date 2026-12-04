"""Split Monitor for a short window (per-cycle dots readable) - train days only (7111 attempt-4 diagnosis)."""
import json, re, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, "tools")
import atspm_plans as AP
sid, day, t0, t1 = sys.argv[1:5]          # day 2026-08-31, t0 '08:00 PM', t1 '09:00 PM'
sp = json.load(open("atsc/sites/7111/split.json"))
assert sp["sets"]["train"]["from"] <= day <= sp["sets"]["train"]["to"] and day not in sp["holidays"]
y, m, d = day.split("-")
out = Path(f"tools/cache/split_window/{sid}_{day}_{t0.replace(':','').replace(' ','')}_{t1.replace(':','').replace(' ','')}")
body = json.dumps({"SignalID": sid, "StartDate": f"{m}/{d}/{y} {t0}", "EndDate": f"{m}/{d}/{y} {t1}",
    "YAxisMax": "180", "Y2AxisMax": "", "MetricTypeID": 2, "SelectedPercentileSplit": "85", "ShowPlanStripes": True,
    "ShowPedActivity": False, "ShowAverageSplit": True, "ShowPercentMaxOutForceOff": True,
    "ShowPercentGapOuts": True, "ShowPercentSkip": True}).encode()
for k in range(4):
    try:
        html = urllib.request.urlopen(urllib.request.Request(f"{AP.BASE}/GetSplitMonitorMetric", data=body, method="POST",
                                                             headers=AP.HEADERS), timeout=240).read().decode()
        break
    except Exception as e:
        print("retry", e); time.sleep(30)
urls = re.findall(r'src="(https://[^"]+\.jpg)"', html)
out.mkdir(parents=True, exist_ok=True)
for i, u in enumerate(urls, 1):
    (out / f"{i:02d}.jpg").write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers=AP.HEADERS), timeout=60).read())
AP.name_charts(out)
print(out, sorted(p.name for p in out.iterdir()))
