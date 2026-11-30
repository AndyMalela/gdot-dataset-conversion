"""7111 Step 5b: controller settings measured from the train-day Timing & Actuation windows (Step 3 pull).

    uv run python atsc/sites/7111/controller_from_tna.py      -> controller_tna.json, printed table

Per phase, over all complete episodes (green start .. end of red clearance inside a chart):
  min green   = length of the darker green shade (the portal draws the minimum-green interval darker), median
  yellow, red = lengths of the yellow and dark-red intervals, median
Per window: the order of green starts inside each barrier group (ring 1: {1,2}, {3,4}; ring 2: {5,6}, {8}) -> which
phase leads, tallied per controller plan number (plan number from the Split Monitor band, splitstats_7111.csv).
Resolution of the 5-min charts: ~0.3 s per pixel. Train days only (split.json guard in exit_split.py).
"""
import csv
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import tna_read  # noqa: E402
from exit_split import CACHE, DAYS, EXTRA, TIMES, train_guard  # noqa: E402

NIGHT = [(d, t) for d in ("2026-09-02", "2026-09-15", "2026-09-23", "2026-10-06") for t in ("20:30", "23:00", "04:00")]
FILES = {1: "01", 2: "02", 3: "03", 4: "04", 5: "05", 6: "06", 8: "07"}


def plan_no(day, hhmm):
    t = hhmm
    for r in csv.DictReader(open(REPO / "intersections/7111/timing/splitstats_7111.csv")):
        if r["date"] == day and r["phase"] == "2" and r["band_start"] <= t < r["band_end"]:
            return r["plan_no"] or "free"
    return "?"


def segments(disp):
    """complete episodes: dict with g, G, Y, R lengths and green start"""
    out, i = [], 0
    while i < len(disp):
        if disp[i][2] in ("g", "G") and disp[i][0] > 0.5:
            ep = defaultdict(float)
            ep["start"] = disp[i][0]
            j = i
            while j < len(disp) and disp[j][2] in ("g", "G", "Y", "R"):
                ep[disp[j][2]] += disp[j][1] - disp[j][0]
                j += 1
            if j < len(disp) and ep["R"] > 0:          # ended inside the chart
                out.append(dict(ep))
            i = j
        else:
            i += 1
    return out


def main():
    train_guard(DAYS + [d for d, _ in EXTRA] + [d for d, _ in NIGHT])
    mins, yel, red, starts_first = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(Counter)
    for day, hh in [(d, t) for d in DAYS for t in TIMES] + EXTRA + NIGHT:
        d = CACHE / f"7111_{day.replace('-', '')}_{hh.replace(':', '')}00_5m_p1234568"
        eps = {}
        for ph, f in FILES.items():
            p = d / f"{f}.jpg"
            if not p.exists():
                continue
            eps[ph] = segments(tna_read.read(p)["phase_display"])
            for e in eps[ph]:
                if e.get("g"):
                    mins[ph].append(e["g"])
                yel[ph].append(e.get("Y", 0))
                red[ph].append(e.get("R", 0))
        pn = plan_no(day, hh)
        for a, b in ((1, 2), (3, 4), (5, 6)):
            # pair each episode of a with the nearest following episode of b in the same group, and vice versa
            for e in eps.get(a, []):
                nxt = [x["start"] - e["start"] for x in eps.get(b, []) if 0 < x["start"] - e["start"] < 60]
                if nxt:
                    starts_first[(pn, f"{a}/{b}")][a] += 1
            for e in eps.get(b, []):
                nxt = [x["start"] - e["start"] for x in eps.get(a, []) if 0 < x["start"] - e["start"] < 60]
                if nxt:
                    starts_first[(pn, f"{a}/{b}")][b] += 1
    med = lambda v: round(st.median(v), 1) if v else None  # noqa: E731
    res = {"min_green": {p: med(v) for p, v in mins.items()}, "min_green_n": {p: len(v) for p, v in mins.items()},
           "min_green_p10_p90": {p: (round(sorted(v)[len(v) // 10], 1), round(sorted(v)[9 * len(v) // 10], 1))
                                 for p, v in mins.items() if v},
           "yellow": {p: med(v) for p, v in yel.items()}, "red_clear": {p: med(v) for p, v in red.items()},
           "lead_by_plan_no": {f"{k[0]} {k[1]}": dict(v) for k, v in sorted(starts_first.items())},
           "source": "controller_from_tna.py, 105 train-day 5-min T&A windows (Step 3 pull) + 12 evening/night windows (plans D, E, F), ~0.3 s per pixel"}
    (HERE / "controller_tna.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
