"""7111 attempt 8 evidence (train days only): the controller's gap time measured directly.

    uv run python atsc/sites/7111/passage_direct.py      -> table, calibration_zones/passage_direct.json

In a gap-out, the green ends one passage time after the phase's last call drops. GDOT's T&A charts draw the phase
call events: 43 = call registered, 44 = call dropped (all detectors of the phase, as the controller sees them). Per
green of a non-coordinated phase (50 train-day 5-min windows with stop-bar presence, tools/cache/tna_events): tail =
green end - last 44 inside the green, kept when no 43 follows it inside the green (the call stayed off to the end).
Gap-outs give tails at the passage time; force-offs give scattered tails (cut before the passage ran out) or none.
The passage estimate per phase = the median tail of greens shorter than the phase's split - yellow - red - 1 s (cannot be a
force-off at the split). Nothing here reads validation-day values.
"""
import datetime as dt
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "tools/lanecheck"))
sys.path.insert(0, str(REPO / "tools"))
from tna_events import read  # noqa: E402

CHART = {1: "01.jpg", 3: "03.jpg", 4: "04.jpg", 5: "05.jpg", 8: "07.jpg"}


def main():
    sp = json.loads((HERE / "split.json").read_text())
    tails, all_tails = defaultdict(list), defaultdict(list)
    for d in sorted((REPO / "tools/cache/tna_events").glob("7111_*_5m_p12345678")):
        day = dt.datetime.strptime(d.name.split("_")[1], "%Y%m%d").strftime("%Y-%m-%d")
        if not sp["sets"]["train"]["from"] <= day <= sp["sets"]["train"]["to"] or day in sp["holidays"]:
            continue
        st0 = dt.datetime.strptime(d.name.split("_")[1] + d.name.split("_")[2], "%Y%m%d%H%M")
        for ph, f in CHART.items():
            if not (d / f).exists():
                continue
            r = read(d / f, st0)
            ev = {x["kind"]: x["on"] for x in r["rows"] if x["kind"] in ("43", "44")}
            greens = []
            for a, b in r["green"]:
                if greens and a - greens[-1][1] < 1.0:
                    greens[-1][1] = b
                else:
                    greens.append([a, b])
            for g0, g1 in greens:
                if g0 < 1 or g1 > 299:
                    continue
                drops = [t for t in ev.get("44", []) if g0 < t <= g1 + 0.3]
                if not drops:
                    continue
                last = max(drops)
                if any(last < t <= g1 for t in ev.get("43", [])):
                    continue
                tail = g1 - last
                all_tails[ph].append((round(g1 - g0, 1), round(tail, 2)))
    sig = json.loads((HERE / "signal.json").read_text())
    res = {}
    for ph, v in sorted(all_tails.items()):
        minsplit = min(p["splits"].get(str(ph), 99) for p in sig["plans"].values())
        cap = minsplit - sig["phases"][str(ph)]["yellow"] - sig["phases"][str(ph)]["red"] - 1.0
        short = [t for g, t in v if g < cap and t >= 0]
        res[f"P{ph}"] = {"greens": len(v), "short_greens": len(short),
                         "passage_est_s": round(st.median(short), 2) if short else None,
                         "p25_p75": (round(float(np.percentile(short, 25)), 2), round(float(np.percentile(short, 75)), 2)) if short else None,
                         "all_tails_median": round(st.median(t for _, t in v), 2)}
        print(f"P{ph}", res[f"P{ph}"])
    (HERE / "calibration_zones" / "passage_direct.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
