"""7111 attempt 7 (train days only): Collier double-left (EB_L) turn speed from the field's discharge.

    uv run python atsc/sites/7111/calibrate_turn_speed.py     -> table, calibration_zones/turn_speed.json

Field (39 one-minute T&A windows over daytime P3 greens, 13 train days x 10:00/13:30/17:00, debug/pull_p3_1min_7111.py,
count zones ch81/ch82, one event per vehicle, exact at ~17 px/s): both lanes merged, median time between successive
vehicles during green + yellow = 1.88 s (175 headways); green seconds per vehicle 2.72.
Model: SUMO's default speed on the left-turn internal lanes (:J7111_14_0 10.5 m/s, :J7111_14_1 9.4 m/s, from the
curve radius) is replaced by a grid value; the same measure on EB_L stop-line crossings, P3 greens starting 09:30-17:30,
4 train weekdays, attempt-6 controller. Chosen: the speed whose median headway is closest to the field's.
Nothing here reads gap-out shares or validation-day values.
"""
import json
import os
import statistics as st
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO))
LANES = [":J7111_14_0", ":J7111_14_1"]
GRID = [None, 8.0, 6.5, 5.0, 4.0]
FIELD_HW, FIELD_SPV = 1.88, 2.72


def job(args):
    day, v = args
    if v is not None:
        os.environ["ATSC_LANE_SPEED_7111"] = json.dumps({ln: v for ln in LANES})
    from atsc.sim.episode import run_window
    from atsc.sim.signal import actuated_from_site
    sig = json.loads((HERE / "signal.json").read_text())
    r = run_window(HERE, day, 9.0, 18.0, actuated_from_site(HERE), mode="plan", seed=1)
    veh = sorted(r["crossings"].get("EB_L", []))
    y = sig["phases"]["3"]["yellow"]
    hw, g_s, n = [], 0.0, 0
    for g in r["greens"]:
        if g["phase"] == 3 and g["end"] == g["end"] and 9.5 * 3600 <= g["start"] < 17.5 * 3600:
            v_ = [t for t in veh if g["start"] <= t <= g["end"] + y + 1]
            if v_:
                hw += [b - a for a, b in zip(v_, v_[1:])]
                g_s += g["end"] - g["start"]
                n += len(v_)
    return v, hw, g_s, n


def main():
    from validate import days
    ds = [str(d) for d in days("train")][2::7][:4]
    acc = defaultdict(lambda: [[], 0.0, 0])
    with ProcessPoolExecutor(20) as pool:
        for v, hw, g_s, n in pool.map(job, [(d, v) for v in GRID for d in ds]):
            acc[v][0] += hw
            acc[v][1] += g_s
            acc[v][2] += n
    res = {"days": ds, "field": {"headway_s": FIELD_HW, "green_s_per_veh": FIELD_SPV}, "sim": {}}
    for v, (hw, g_s, n) in acc.items():
        res["sim"][str(v)] = {"headway_s": round(st.median(hw), 2), "green_s_per_veh": round(g_s / n, 2), "n": len(hw)}
        print("turn speed", v, res["sim"][str(v)])
    best = min(acc, key=lambda v: abs(st.median(acc[v][0]) - FIELD_HW))
    res["chosen_m_s"] = best
    print("chosen", best)
    (HERE / "calibration_zones" / "turn_speed.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
