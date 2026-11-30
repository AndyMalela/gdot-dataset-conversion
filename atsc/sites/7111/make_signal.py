"""Write atsc/sites/7111/signal.json: everything the NEMA engine needs for SIG 7111, with sources (MODEL_LOG Step 5b).

    uv run python atsc/sites/7111/make_signal.py

Sources (GDOT ATSPM):
  plans (cycle, splits)   intersections/7111/timing/timing_plan_7111.json (Split Monitor reads, tools/atspm_plans.py)
  plan of each band       the controller's own plan number printed on the Split Monitor chart
                          (splitstats_7111.csv plan_no); a band whose split read failed its checks takes the verified
                          plan with the same controller plan number (e.g. "O" = plan 10 = A: P6 read off the force-off
                          dots at 80 s, the programmed line is at 65 s; checked on the 2026-09-09 chart)
  clearances, min greens  controller_tna.json (105 train-day T&A windows, medians; controller_from_tna.py)
  lead / lag per plan     controller_tna.json (order of green starts in each barrier group, by plan number);
                          plans without a measurement: the plan-10/11/20 order, listed under notes
  pedestrians             NOT YET READ (crosswalks on all legs; GDOT's approach table lists no ped phase):
                          ped_min 0, no pushes -> listed as pending
Phase 7 does not exist at 7111; it is kept as an empty phase (never called, no split) because the engine expects two
phases per barrier group.
"""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = HERE.parents[2] / "intersections/7111/timing"
PLAN_NO = {"10": "A", "11": "B", "20": "C", "34": "D", "37": "E", "17": "F", "31": "G"}   # controller no. -> letter
FREE_NO = {"48"}
DEFAULT_RINGS = {"1": [[1, 2], [4, 3]], "2": [[5, 6], [7, 8]]}


def main():
    tp = json.loads((T / "timing_plan_7111.json").read_text())
    tna = json.loads((HERE / "controller_tna.json").read_text())
    plans = {}
    for no, k in PLAN_NO.items():
        p = tp["plans"][k]
        bad = [c for c in p["checks"] if c != "ok" and not c.startswith("closes within 1 s")]
        assert not bad, (k, bad)
        plans[k] = {"plan_no": no, "cycle": p["cycle_s"], "splits": {int(q): s for q, s in p["splits_s"].items()},
                    "coordinated": [2, 6], "termination": p.get("termination", {})}
    # lead/lag per plan number
    lead_meas = defaultdict(dict)
    for key, cnt in tna["lead_by_plan_no"].items():
        no, pair = key.split()
        tot = sum(cnt.values())
        win, n = max(cnt.items(), key=lambda x: x[1])
        lead_meas[no][pair] = (int(win), n, tot)
    unmeasured = []
    for k, p in plans.items():
        m = lead_meas.get(p["plan_no"])
        if not m:
            unmeasured.append(k)
            continue
        r1a = [1, 2] if m["1/2"][0] == 1 else [2, 1]
        r1b = [4, 3] if m["3/4"][0] == 4 else [3, 4]
        r2a = [5, 6] if m["5/6"][0] == 5 else [6, 5]
        p["rings"] = {"1": [r1a, r1b], "2": [r2a, [7, 8]]}
        p["lead_evidence"] = {pair: f"{w} first in {n} of {t}" for pair, (w, n, t) in m.items()}

    y = {int(k): v for k, v in tna["yellow"].items()}
    r = {int(k): v for k, v in tna["red_clear"].items()}
    mg = {int(k): v for k, v in tna["min_green"].items()}
    max_green = {q: max(pl["splits"][q] - y[q] - r[q] for pl in plans.values() if pl["splits"].get(q, 0) > 0)
                 for q in (1, 2, 3, 4, 5, 6, 8)}
    phases = {q: {"min_green": mg[q], "min_green_n": tna["min_green_n"][str(q)], "yellow": y[q], "red": r[q],
                  "ped_min": 0.0, "recall": False, "max_green_free": round(max_green[q], 1)} for q in (1, 2, 3, 4, 5, 6, 8)}
    phases[7] = {"min_green": 0.0, "min_green_n": 0, "yellow": 0.0, "red": 0.0, "ped_min": 0.0, "recall": False,
                 "max_green_free": 0.0, "note": "does not exist at 7111 (placeholder, never called)"}

    # schedule per date from the Split Monitor bands, by controller plan number
    bands = defaultdict(list)                       # date -> [(start, end, plan_no)] from the Split Monitor reads
    for row in csv.DictReader(open(T / "splitstats_7111.csv")):
        if row["phase"] == "2":
            bands[row["date"]].append((row["band_start"], row["band_end"], row["plan_no"]))
    hm = lambda t: int(t[:2]) * 60 + int(t[3:])  # noqa: E731

    def plan_no_of(date, start, end):
        mid = (hm(start) + hm(end)) / 2
        hit = [no for a, b, no in bands.get(date, []) if hm(a) <= mid < hm(b)]
        return hit[0] if hit else ""
    schedule, unknown = {}, Counter()
    for row in csv.DictReader(open(T / "plans_7111.csv")):
        no = plan_no_of(row["date"], row["start"], row["end"])
        if no in PLAN_NO:
            name = PLAN_NO[no]
        elif no in FREE_NO or row["kind"] == "free":
            name = "FREE"
        else:
            unknown[(no, row["plan"])] += 1
            continue                                # band skipped: previous plan continues
        schedule.setdefault(row["date"], []).append([row["start"], name])
    canonical = Counter(tuple(map(tuple, v)) for v in schedule.values()).most_common(1)[0][0]
    out = {
        "signal": "7111", "tls": "7111",
        "rings": DEFAULT_RINGS, "phases": {str(q): v for q, v in sorted(phases.items())}, "plans": plans,
        "schedule_by_date": schedule, "canonical_schedule": {"weekday": [list(x) for x in canonical]},
        "ped_calls_per_h": {},
        "notes": {
            "plans": "letters A-G = controller plans 10, 11, 20, 34, 37, 17, 31 (Split Monitor band labels); bands read "
                     "as K/M/N (plan 34) take D, O (plan 10) takes A, L (plan 37) takes E: same controller plan, split "
                     "read failed its checks; B and C close within 1 s (rounding)",
            "lead_lag": "measured per plan number from T&A windows: " + json.dumps(
                {k: p.get("lead_evidence", "not measured: default order") for k, p in plans.items()}),
            "lead_unmeasured": unmeasured,
            "clearances_min_greens": "medians over 105 train-day T&A windows (controller_tna.json); the single-window "
                                     "clearance.json (2026-08-31 17:05) is kept for comparison",
            "pedestrians": "PENDING: not yet read; ped_min 0 and no pushes until measured",
            "offsets": "PENDING: from the neighbour T&A windows (Step 5e)",
            "schedule_skipped_bands": {f"{k[0]}/{k[1]}": v for k, v in unknown.items()},
            "phase7": "placeholder, never called",
        },
    }
    (HERE / "signal.json").write_text(json.dumps(out, indent=1))
    print("plans", {k: (p["cycle"], p.get("rings")) for k, p in plans.items()})
    print("unmeasured lead:", unmeasured, "skipped bands:", dict(unknown))
    print("canonical weekday schedule:", canonical)
    for q, p in sorted(phases.items()):
        print(f"  P{q}: min {p['min_green']}  Y {p['yellow']}  R {p['red']}  max(free) {p['max_green_free']}")


if __name__ == "__main__":
    main()
