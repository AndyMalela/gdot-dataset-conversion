"""7111 attempt 5 (train days only): stop-bar zone length L (upstream of the stop line) and reach J past the stop line
(into the turn/through path), fitted jointly to two measured times per zone.

    uv run python atsc/sites/7111/calibrate_into.py field    -> calibration_zones/field_into.json
    uv run python atsc/sites/7111/calibrate_into.py sim      -> calibration_zones/sim_into.json, table, chosen (L, J)
    uv run python atsc/sites/7111/calibrate_into.py apply    -> detectors.json zone_m + into_junction, add file rebuilt

Why (VALIDATION.md, diagnosis before attempt 5): in the field a car waiting at the Collier left stop line keeps its
zone on 8-15 s after the green starts; with a zone ending at the stop line the model clears in a few seconds, so its
night greens end by gap where the field's run into P3's short split (33 % force-offs).

Two field times per zone (same 49 train-day T&A windows as attempt 3, calibrate_zones.read):
  PASS   median occupancy of activations that start and end inside one own green, < 10 s (attempt 3's measure)
  CLEAR  median time from green start to the off of the activation that was already on at green start (on more
         than 0.5 s before the green, off inside the green or its 3 s after)
Model: the same two measures on the simulated detector log, joint grid L x J, 4 train weekdays 06:00-24:00, GDOT plan,
attempt-4 controller. J is capped by the first internal lane of the movement (P1 4.9 m, P5 7.9 m, driveway left
7.7 m: SUMO splits the left-turn path there). Chosen per zone: the (L, J) with the smallest
  |PASS_sim - PASS_field| / PASS_field + |CLEAR_sim - CLEAR_field| / CLEAR_field.
Rule written before any run; nothing here reads gap-out shares or validation-day values.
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
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))
import calibrate_zones as cz  # noqa: E402

LG = [8, 12, 16, 24, 30, 36]
JG = [0, 4, 8, 12, 16, 20]
N_DAYS = 4
OUT = cz.OUT


def clear_times(intervals, greens):
    out = []
    for g0, g1 in greens:
        for a, b in intervals:
            if a < g0 - 0.5 and g0 < b <= g1 + 3.0:
                out.append(b - g0)
    return out


def field():
    import datetime as dt
    sp = json.loads((HERE / "split.json").read_text())
    guard = lambda d: sp["sets"]["train"]["from"] <= d <= sp["sets"]["train"]["to"] and d not in sp["holidays"]  # noqa: E731
    pas, clr = defaultdict(list), defaultdict(list)
    n = 0
    for d in sorted(cz.CACHE.glob("7111_*_5m_p12345678")):
        day = dt.datetime.strptime(d.name.split("_")[1], "%Y%m%d").strftime("%Y-%m-%d")
        if not guard(day):
            continue
        n += 1
        for f, chs in cz.CHARTS.items():
            if not (d / f).exists():
                continue
            r = cz.read(d / f)
            if len(r["rows"]) != len(chs):
                continue
            gr = [g for g in r["green"] if g[0] > 1.0 and g[1] < 299.0]          # whole greens inside the chart
            for ch, row in zip(chs, r["rows"]):
                iv = cz.intervals(row)
                pas[ch] += [b - a for a, b in iv if 0 < a and b < 300 and cz.inside(a, b, r["green"])]
                clr[ch] += clear_times(iv, gr)
    res = {"windows": n,
           "pass_s": {f"ch{c}": round(st.median(v), 2) for c, v in pas.items() if v},
           "clear_s": {f"ch{c}": round(st.median(v), 2) for c, v in clr.items() if v},
           "n_pass": {f"ch{c}": len(v) for c, v in pas.items()}, "n_clear": {f"ch{c}": len(v) for c, v in clr.items()},
           "source": "calibrate_into.py field (docstring)"}
    (OUT / "field_into.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def job(args):
    day, key, add = args
    os.environ["ATSC_DETECTORS_ADD_7111"] = str(add)
    from atsc.sim.episode import run_window
    from atsc.sim.signal import actuated_from_site
    res = run_window(HERE, day, float(cz.H0), float(cz.H1), actuated_from_site(HERE), mode="plan", seed=1,
                     record_events=True)
    ev = res["events"]
    greens = defaultdict(list)
    for g in res["greens"]:
        if g["end"] == g["end"]:
            greens[g["phase"]].append((g["start"], g["end"]))
    out = {}
    for ch, ph in cz.PHASE.items():
        iv = [(a, b) for a, b in ev["stopbar"].get(f"ch{ch}", []) if cz.H0 * 3600 <= a < cz.H1 * 3600]
        out[f"ch{ch}"] = ([b - a for a, b in iv if cz.inside(a, b, greens[ph])], clear_times(iv, greens[ph]))
    return key, out


def sim():
    from atsc.sim.detectors import build
    from atsc.sim.run import net_file
    from validate import days as split_days
    ds = [str(d) for d in split_days("train")]
    ds = ds[3:: max(1, len(ds) // N_DAYS)][:N_DAYS]
    adds = {}
    for L in LG:
        for J in JG:
            spec = json.loads((HERE / "detectors.json").read_text())
            for d in spec["detectors"]:
                if d["ch"] in cz.PHASE:
                    d["zone_m"] = min(float(L), cz.DRIVEWAY_MAX) if d["leg"] == "WB" else float(L)
                    d["into_junction"] = float(J)
            adds[(L, J)] = OUT / f"detectors_L{L}_J{J}.add.xml"
            build(HERE, net_file(HERE), adds[(L, J)], spec=spec)
    acc = defaultdict(lambda: defaultdict(lambda: ([], [])))
    with ProcessPoolExecutor(22) as pool:
        for key, out in pool.map(job, [(d, k, a) for k, a in adds.items() for d in ds]):
            for ch, (p, c) in out.items():
                acc[ch][key][0].extend(p)
                acc[ch][key][1].extend(c)
    f = json.loads((OUT / "field_into.json").read_text())
    res = {"days": ds, "L_grid": LG, "J_grid": JG, "sim": {}, "chosen": {}}
    for ch in acc:
        tab = {}
        for (L, J), (p, c) in acc[ch].items():
            if len(p) >= 5 and len(c) >= 5:
                tab[f"{L},{J}"] = (round(st.median(p), 2), round(st.median(c), 2), len(p), len(c))
        res["sim"][ch] = tab
        if ch in f["pass_s"] and ch in f["clear_s"] and tab:
            fp, fc = f["pass_s"][ch], f["clear_s"][ch]
            best = min(tab, key=lambda k: abs(tab[k][0] - fp) / fp + abs(tab[k][1] - fc) / fc)
            res["chosen"][ch] = {"L": int(best.split(",")[0]), "J": int(best.split(",")[1]),
                                 "sim_pass": tab[best][0], "sim_clear": tab[best][1], "field_pass": fp, "field_clear": fc}
        print(ch, "field", f["pass_s"].get(ch), f["clear_s"].get(ch), "->", res["chosen"].get(ch))
    (OUT / "sim_into.json").write_text(json.dumps(res, indent=1))


def apply():
    from atsc.sim.detectors import build
    from atsc.sim.run import net_file
    res = json.loads((OUT / "sim_into.json").read_text())
    det = json.loads((HERE / "detectors.json").read_text())
    for d in det["detectors"]:
        c = res["chosen"].get(f"ch{d['ch']}")
        if c:
            d["zone_m"] = float(min(c["L"], cz.DRIVEWAY_MAX) if d["leg"] == "WB" else c["L"])
            d["into_junction"] = float(c["J"])
    det["zone_m_source"] = ("attempt 5 (calibrate_into.py): per zone, length L upstream of the stop line and reach J past "
                            "it, fitted jointly to the field's single-vehicle occupancy and the clear time of the vehicle "
                            "waiting at green start (49 train-day T&A windows); other zones keep stopbar_zone_m")
    (HERE / "detectors.json").write_text(json.dumps(det, indent=1))
    build(HERE, net_file(HERE), HERE / "network" / "detectors.add.xml")
    print({k: (v["L"], v["J"]) for k, v in res["chosen"].items()})


if __name__ == "__main__":
    {"field": field, "sim": sim, "apply": apply}[sys.argv[1]]()
