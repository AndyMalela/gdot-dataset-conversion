"""7111 attempt-3 diagnosis (train days only): stop-bar presence-zone length per zone, from the measured
single-vehicle occupancy time. Same rule as atsc/sites/137/calibrate_zones.py (v3 step A2 at 137).

    uv run python atsc/sites/7111/calibrate_zones.py field    -> calibration_zones/field_occupancy.json (charts only)
    uv run python atsc/sites/7111/calibrate_zones.py sim      -> simulated occupancy per zone length (grid), table
    uv run python atsc/sites/7111/calibrate_zones.py apply    -> detectors.json zone_m + network/detectors.add.xml

Why: attempts 1-2 fitted one EFFECTIVE gap time per phase; four of five phases sat at the top of the grid (12 s),
which held night greens too long (P1 plans E/F +6-7 s). Gap-out depends on the passage time AND on how long one
vehicle keeps the zone occupied (zone length), which GDOT does not publish (12 m assumed).

Field (GDOT Timing & Actuation charts with stop-bar presence, 48 train-day 5-min windows, 8 days x 07:00, 10:00,
13:30, 17:00, 20:30, 23:00; debug/pull_occ_7111.py): per zone, activations [on, off] that start and end inside one
green of the zone's own phase and last < 10 s; PASS = median. A grey "off" square that sits on a display colour
edge (the edge blends into grey over the whole row height) is not a marker and is dropped.
Sim: the model with zone length L for every measured zone (grid), GDOT plan, 06:00-24:00 on 6 train weekdays, the
same measurement on the simulated detector log. Chosen L = closest simulated median. Nothing here reads gap-out shares
or any other validation statistic.
"""
import datetime as dt
import json
import os
import statistics as st
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools/lanecheck"))
sys.path.insert(0, str(REPO / "tools"))
OUT = HERE / "calibration_zones"
CACHE = REPO / "tools/cache/tna_events"
GRID = [8, 12, 16, 20, 24, 30, 36, 48]
SIM_DAYS = 6
H0, H1 = 6, 24
# chart file -> detector rows in chart order (labels checked on 7111_20260910_2200: 01 ch1; 03 ch9, ch10;
# 04 ch11, ch12; 05 ch19; 07 ch31)
CHARTS = {"01.jpg": [1], "03.jpg": [9, 10], "04.jpg": [11, 12], "05.jpg": [19], "07.jpg": [31]}
DRIVEWAY_MAX = 46.9                 # D_in length 47.02 m (network); the 48 m grid point is 46.9 m there
PHASE = {1: 1, 9: 3, 10: 3, 11: 4, 12: 4, 19: 5, 31: 8}


def read(path):
    from tna_events import _blobs, frame
    im = np.asarray(Image.open(path).convert("RGB")).astype(int)
    (x0, x1), lines = frame(path)
    W = x1 - x0
    t = lambda x: (x + 2) / W * 300.0  # noqa: E731
    res = {"green": [], "rows": []}
    for i, (ya, yb) in enumerate(zip(lines[:-1], lines[1:])):
        sub = im[ya + 2:yb - 1, x0 + 2:x1 - 1]
        if i == 0:
            mid = sub[sub.shape[0] // 2]
            g = (mid[:, 1] > 150) & (mid[:, 0] < 140)
            x, gs = 0, []
            while x < len(g):
                if g[x]:
                    a = x
                    while x < len(g) and g[x]:
                        x += 1
                    gs.append([t(a), t(x)])
                x += 1
            for a, b in gs:                                  # grid lines split one green: merge gaps < 1 s
                if res["green"] and a - res["green"][-1][1] < 1.0:
                    res["green"][-1][1] = b
                else:
                    res["green"].append([a, b])
            continue
        dark = sub.sum(axis=2) < 200
        grid = dark.mean(axis=0) > 0.8
        black = sub.sum(axis=2) < 110
        black[:, grid] = False
        tall = black & (black.sum(axis=0) >= 3)[None, :]
        grey = (np.abs(sub[:, :, 0] - 120) < 30) & (np.abs(sub[:, :, 1] - 140) < 30) & (np.abs(sub[:, :, 2] - 150) < 30)
        grey[:, grey.mean(axis=0) > 0.6] = False             # colour-edge blend spans the row: not a marker
        res["rows"].append({"on": [t(x) for x in _blobs(tall)], "off": [t(x) for x in _blobs(grey)]})
    n = len(res["rows"])
    res["rows"] = res["rows"][:n - 2]                        # last two rows: phase events 43 / 44
    return res


def intervals(row):
    ons, offs, out = sorted(row["on"]), sorted(row["off"]), []
    if offs and (not ons or offs[0] < ons[0]):
        out.append((0.0, offs.pop(0)))
    for a in ons:
        b = next((o for o in offs if o > a), 300.0)
        if offs and b in offs:
            offs.remove(b)
        out.append((a, b))
    return out


def inside(a, b, greens):
    return any(g0 <= a and b <= g1 for g0, g1 in greens) and b - a < 10


def field():
    sp = json.loads((HERE / "split.json").read_text())
    guard = lambda d: sp["sets"]["train"]["from"] <= d <= sp["sets"]["train"]["to"] and d not in sp["holidays"]  # noqa: E731
    pas, per_time, used = defaultdict(list), defaultdict(lambda: defaultdict(list)), 0
    for d in sorted(CACHE.glob("7111_*_5m_p12345678")):
        day = dt.datetime.strptime(d.name.split("_")[1], "%Y%m%d").strftime("%Y-%m-%d")
        if not guard(day):
            continue
        hh = d.name.split("_")[2]
        used += 1
        for f, chs in CHARTS.items():
            if not (d / f).exists():
                continue
            r = read(d / f)
            if len(r["rows"]) != len(chs):
                print("row count differs", d.name, f, len(r["rows"]))
                continue
            for ch, row in zip(chs, r["rows"]):
                for a, b in intervals(row):
                    if 0 < a and b < 300 and inside(a, b, r["green"]):
                        pas[ch].append(b - a)
                        per_time[ch][hh].append(b - a)
    res = {"windows": used, "pass_s": {f"ch{c}": round(st.median(v), 2) for c, v in pas.items()},
           "n": {f"ch{c}": len(v) for c, v in pas.items()},
           "p25_p75": {f"ch{c}": (round(np.percentile(v, 25), 2), round(np.percentile(v, 75), 2)) for c, v in pas.items()},
           "median_by_window_start": {f"ch{c}": {h: (round(st.median(v), 2), len(v)) for h, v in sorted(by.items())}
                                      for c, by in per_time.items()},
           "source": "calibrate_zones.py field (docstring)"}
    OUT.mkdir(exist_ok=True)
    (OUT / "field_occupancy.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def job(args):
    day, L, add = args
    os.environ["ATSC_DETECTORS_ADD_7111"] = str(add)
    from atsc.sim.episode import run_window
    from atsc.sim.signal import actuated_from_site
    res = run_window(HERE, day, float(H0), float(H1), actuated_from_site(HERE), mode="plan", seed=1, record_events=True)
    ev = res["events"]
    greens = defaultdict(list)
    for g in res["greens"]:
        if g["end"] == g["end"]:
            greens[g["phase"]].append((g["start"], g["end"]))
    out = {}
    for ch, ph in PHASE.items():
        key = f"ch{ch}"
        out[key] = [b - a for a, b in ev["stopbar"].get(key, []) if H0 * 3600 <= a < H1 * 3600
                    and inside(a, b, greens[ph])]
    return L, out


def sim():
    from atsc.sim.detectors import build
    from atsc.sim.run import net_file
    from validate import days as split_days
    ds = [str(d) for d in split_days("train")]
    ds = ds[1:: max(1, len(ds) // SIM_DAYS)][:SIM_DAYS]
    OUT.mkdir(exist_ok=True)
    adds = {}
    for L in GRID:
        adds[L] = OUT / f"detectors_{L}m.add.xml"
        spec = json.loads((HERE / "detectors.json").read_text())
        for d in spec["detectors"]:              # the driveway lanes are 47.0 m long: a zone cannot exceed them
            d["zone_m"] = min(float(L), DRIVEWAY_MAX) if d["leg"] == "WB" else float(L)
        build(HERE, net_file(HERE), adds[L], spec=spec)
    occ = defaultdict(lambda: defaultdict(list))
    with ProcessPoolExecutor(min(22, len(GRID) * len(ds))) as pool:
        for L, out in pool.map(job, [(d, L, adds[L]) for L in GRID for d in ds]):
            for ch, v in out.items():
                occ[ch][L] += v
    f = json.loads((OUT / "field_occupancy.json").read_text())["pass_s"]
    res = {"days": ds, "grid": GRID, "sim_median": {}, "n": {}, "chosen": {}}
    print("days:", ds)
    print("zone  phase  field PASS s | sim median by zone length (m) | chosen")
    for ch in (f"ch{c}" for c in PHASE):
        sims = {L: st.median(v) for L, v in occ[ch].items() if len(v) >= 5}
        res["sim_median"][ch] = {L: round(v, 2) for L, v in sims.items()}
        res["n"][ch] = {L: len(v) for L, v in occ[ch].items()}
        if ch in f and sims:
            res["chosen"][ch] = min(sims, key=lambda L: abs(sims[L] - f[ch]))
        print(f"{ch:5s} P{PHASE[int(ch[2:])]}  {f.get(ch, float('nan')):5.2f} | "
              + " ".join(f"{L}m:{v:.2f}" for L, v in sorted(sims.items())) + f" | {res['chosen'].get(ch)} m")
    (OUT / "sim_occupancy.json").write_text(json.dumps(res, indent=1))


def apply():
    from atsc.sim.detectors import build
    from atsc.sim.run import net_file
    res = json.loads((OUT / "sim_occupancy.json").read_text())
    f = json.loads((OUT / "field_occupancy.json").read_text())["pass_s"]     # the final field file (re-chosen)
    res["chosen"] = {ch: int(min(sims, key=lambda L: abs(sims[L] - f[ch])))
                     for ch, sims in res["sim_median"].items() if ch in f and sims}
    (OUT / "sim_occupancy.json").write_text(json.dumps(res, indent=1))
    det = json.loads((HERE / "detectors.json").read_text())
    for d in det["detectors"]:
        c = f"ch{d['ch']}"
        if c in res["chosen"]:
            d["zone_m"] = float(res["chosen"][c])
    det["zone_m_source"] = ("attempt 3 (calibrate_zones.py): per-zone length whose simulated single-vehicle occupancy "
                            "(median, activations inside one own green) matches the field's (48 train-day T&A windows); "
                            f"grid {res['grid']} m on {len(res['days'])} train weekdays; other zones keep stopbar_zone_m")
    (HERE / "detectors.json").write_text(json.dumps(det, indent=1))
    build(HERE, net_file(HERE), HERE / "network" / "detectors.add.xml")
    print("zone_m:", res["chosen"])


if __name__ == "__main__":
    {"field": field, "sim": sim, "apply": apply}[sys.argv[1]]()
