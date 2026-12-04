"""7111 attempt-7 diagnosis (train days only): do Collier left turners (P3) discharge more slowly in the field than in the
model? If the field's long daytime P3 greens come from slow discharge (e.g. blocked by Peachtree NB traffic), the model
needs that, not a 12 s gap time.

    uv run python atsc/sites/7111/p3_discharge.py field     -> per plan: green s, vehicles per green, s per vehicle,
                                                              median headway (both lanes), idle tail (green end - last car)
    uv run python atsc/sites/7111/p3_discharge.py sim       -> the same from the model (attempt-6 settings), 4 train days

Field: Step-3 T&A charts (tools/cache/tna_lanecheck, 13 train days x 07:00-18:30), P3 chart rows ch81/ch82 = the two
left-lane count zones (one event per vehicle). Model: stop-line crossing times of EB_L (episode crossings).
A vehicle belongs to a green if it is counted between green start and the end of yellow + 1 s.
Only whole greens (inside the chart) with >= 1 vehicle.
"""
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO))


def stats(greens):
    """greens: [(plan, g0, g1, y1, [vehicle times])] -> per plan summary"""
    by = defaultdict(list)
    for p, g0, g1, y1, v in greens:
        v = sorted(t for t in v if g0 <= t <= y1 + 1.0)
        if not v:
            continue
        hw = [b - a for a, b in zip(v, v[1:])]
        by[p].append((g1 - g0, len(v), hw, g1 - v[-1]))
    out = {}
    for p, rows in sorted(by.items()):
        out[p] = {"greens": len(rows), "green_s": round(st.median(r[0] for r in rows), 1),
                  "veh_per_green": round(st.mean(r[1] for r in rows), 1),
                  "s_per_veh": round(sum(r[0] for r in rows) / sum(r[1] for r in rows), 2),
                  "headway_s": round(st.median([h for r in rows for h in r[2]]), 2) if any(r[2] for r in rows) else None,
                  "idle_tail_s": round(st.median(r[3] for r in rows), 1)}
    return out


def field():
    import tna_read
    from controller_from_tna import plan_no
    from exit_split import CACHE, DAYS, TIMES, train_guard
    train_guard(DAYS)
    sig = json.loads((HERE / "signal.json").read_text())
    no2 = {p["plan_no"]: k for k, p in sig["plans"].items()}
    greens = []
    for day in DAYS:
        for hh in TIMES:
            f = CACHE / f"7111_{day.replace('-', '')}_{hh.replace(':', '')}00_5m_p1234568" / "03.jpg"
            if not f.exists():
                continue
            r = tna_read.read(f)
            if len(r["rows"]) != 4:
                continue
            plan = no2.get(plan_no(day, hh), "?")
            veh = r["rows"][2] + r["rows"][3]
            disp = r["phase_display"]
            for i, (a, b, s) in enumerate(disp):
                if s in ("g", "G") and (i == 0 or disp[i - 1][2] not in ("g", "G")) and a > 0.5:
                    j = i
                    while j < len(disp) and disp[j][2] in ("g", "G"):
                        j += 1
                    if j < len(disp) and disp[j][2] == "Y" and disp[j][1] < 299:
                        greens.append((plan, a, disp[j][0], disp[j][1], veh))
    res = stats(greens)
    (HERE / "calibration_zones" / "p3_discharge_field.json").write_text(json.dumps(res, indent=1))
    for p, v in res.items():
        print("field", p, v)


def job(day):
    from atsc.sim.episode import run_window
    from atsc.sim.signal import actuated_from_site
    from atsc.sim.demand import schedule
    import datetime as dt
    sig = json.loads((HERE / "signal.json").read_text())
    r = run_window(HERE, day, 6.5, 19.0, actuated_from_site(HERE), mode="plan", seed=1)
    sch = schedule(sig, dt.date.fromisoformat(day))
    veh = r["crossings"].get("EB_L", [])
    y = sig["phases"]["3"]["yellow"]
    out = []
    for g in r["greens"]:
        if g["phase"] == 3 and g["end"] == g["end"] and 6.5 * 3600 <= g["start"] < 19 * 3600:
            plan = [n for t0, n in sch if t0 <= g["start"]][-1]
            out.append((plan, g["start"], g["end"], g["end"] + y, [t for t in veh if g["start"] - 1 <= t <= g["end"] + y + 1]))
    return out


def sim():
    from multiprocessing import Pool
    from validate import days
    ds = [str(d) for d in days("train")][2::7][:4]
    with Pool(4) as p:
        greens = [g for gs in p.map(job, ds) for g in gs]
    res = stats(greens)
    (HERE / "calibration_zones" / "p3_discharge_sim.json").write_text(json.dumps({"days": ds, **res}, indent=1))
    for p, v in res.items():
        print("sim  ", p, v)


if __name__ == "__main__":
    {"field": field, "sim": sim}[sys.argv[1]]()
