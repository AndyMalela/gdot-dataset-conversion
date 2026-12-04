"""7111 attempt 8 (train days only): stop-bar zones fitted to the controller's PHASE CALL, not to one presence zone.

    uv run python atsc/sites/7111/calibrate_calls.py field   -> calibration_zones/field_calls.json
    uv run python atsc/sites/7111/calibrate_calls.py sim     -> calibration_zones/sim_calls.json, chosen (L, J) per phase
    uv run python atsc/sites/7111/calibrate_calls.py apply   -> detectors.json zone_m + into_junction, add file rebuilt

Why: the field gap time measured from the call events is about 3 s (passage_direct.py), not the fitted 12 s. The
controller extends on its phase call, which GDOT draws as events 43 (call on) / 44 (call off). Each lane also has a
count zone assigned to the same phase (ATSPM detector table), so the call can stay on longer than one presence zone.
Attempts 3/5 fitted the model zones to the presence zones alone.

Field (50 train-day 5-min windows, tools/cache/tna_events): call intervals = each 43 paired with the next 44.
  PASS   median length of call intervals that start and end inside one green, < 10 s
  CLEAR  median time from green start to the 44 that ends a call already on more than 0.5 s before the green
Model: the union of the phase's zones (P1 ch1; P3 ch9+ch10; P4 ch11+ch12; P5 ch19; P8 ch31), the same two measures;
joint grid L {8, 12, 16, 24, 30, 36} m x J {0, 4, 8, 12, 16, 20} m, the same L and J for every zone of a phase;
4 train weekdays, 06:00-24:00, attempt-8 controller (measured passage). Chosen per phase: smallest
|PASS_sim - PASS_field| / PASS_field + |CLEAR_sim - CLEAR_field| / CLEAR_field. Rule written before any run.
"""
import datetime as dt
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
sys.path.insert(0, str(REPO / "tools/lanecheck"))
sys.path.insert(0, str(REPO / "tools"))
import calibrate_zones as cz  # noqa: E402
from calibrate_into import clear_times  # noqa: E402

ZONES = {1: [1], 3: [9, 10], 4: [11, 12], 5: [19], 8: [31]}
CHART = {1: "01.jpg", 3: "03.jpg", 4: "04.jpg", 5: "05.jpg", 8: "07.jpg"}
LG = [8, 12, 16, 24, 30, 36]
JG = [0, 4, 8, 12, 16, 20]
N_DAYS = 4
OUT = cz.OUT


def union(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [tuple(x) for x in out]


def field():
    from tna_events import read
    sp = json.loads((HERE / "split.json").read_text())
    pas, clr = defaultdict(list), defaultdict(list)
    n = 0
    for d in sorted(cz.CACHE.glob("7111_*_5m_p12345678")):
        day = dt.datetime.strptime(d.name.split("_")[1], "%Y%m%d").strftime("%Y-%m-%d")
        if not sp["sets"]["train"]["from"] <= day <= sp["sets"]["train"]["to"] or day in sp["holidays"]:
            continue
        n += 1
        st0 = dt.datetime.strptime(d.name.split("_")[1] + d.name.split("_")[2], "%Y%m%d%H%M")
        for ph, f in CHART.items():
            if not (d / f).exists():
                continue
            r = read(d / f, st0)
            ev = {x["kind"]: sorted(x["on"]) for x in r["rows"] if x["kind"] in ("43", "44")}
            ons, offs = ev.get("43", []), list(ev.get("44", []))
            iv = []
            if offs and (not ons or offs[0] < ons[0]):
                iv.append((0.0, offs.pop(0)))
            for a in ons:
                b = next((o for o in offs if o > a), 300.0)
                if b in offs:
                    offs.remove(b)
                iv.append((a, b))
            greens = []
            for a, b in r["green"]:
                if greens and a - greens[-1][1] < 1.0:
                    greens[-1][1] = b
                else:
                    greens.append([a, b])
            pas[ph] += [b - a for a, b in iv if 0 < a and b < 300 and cz.inside(a, b, greens)]
            clr[ph] += clear_times(iv, [g for g in greens if g[0] > 1 and g[1] < 299])
    res = {"windows": n, "pass_s": {f"P{p}": round(st.median(v), 2) for p, v in pas.items() if v},
           "clear_s": {f"P{p}": round(st.median(v), 2) for p, v in clr.items() if v},
           "n_pass": {f"P{p}": len(v) for p, v in pas.items()}, "n_clear": {f"P{p}": len(v) for p, v in clr.items()}}
    (OUT / "field_calls.json").write_text(json.dumps(res, indent=1))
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
    for ph, chs in ZONES.items():
        iv = union([(a, b) for c in chs for a, b in ev["stopbar"].get(f"ch{c}", [])
                    if cz.H0 * 3600 <= a < cz.H1 * 3600])
        out[f"P{ph}"] = ([b - a for a, b in iv if cz.inside(a, b, greens[ph])], clear_times(iv, greens[ph]))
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
            for ph, (p, c) in out.items():
                acc[ph][key][0].extend(p)
                acc[ph][key][1].extend(c)
    f = json.loads((OUT / "field_calls.json").read_text())
    res = {"days": ds, "L_grid": LG, "J_grid": JG, "sim": {}, "chosen": {}}
    for ph in acc:
        tab = {f"{L},{J}": (round(st.median(p), 2), round(st.median(c), 2), len(p), len(c))
               for (L, J), (p, c) in acc[ph].items() if len(p) >= 5 and len(c) >= 5}
        res["sim"][ph] = tab
        if ph in f["pass_s"] and ph in f["clear_s"] and tab:
            fp, fc = f["pass_s"][ph], f["clear_s"][ph]
            best = min(tab, key=lambda k: abs(tab[k][0] - fp) / fp + abs(tab[k][1] - fc) / fc)
            res["chosen"][ph] = {"L": int(best.split(",")[0]), "J": int(best.split(",")[1]), "sim_pass": tab[best][0],
                                 "sim_clear": tab[best][1], "field_pass": fp, "field_clear": fc}
        print(ph, "field", f["pass_s"].get(ph), f["clear_s"].get(ph), "->", res["chosen"].get(ph))
    (OUT / "sim_calls.json").write_text(json.dumps(res, indent=1))


def apply():
    from atsc.sim.detectors import build
    from atsc.sim.run import net_file
    res = json.loads((OUT / "sim_calls.json").read_text())
    det = json.loads((HERE / "detectors.json").read_text())
    for d in det["detectors"]:
        c = res["chosen"].get(f"P{d['phase']}") if d["ch"] in cz.PHASE else None
        if c:
            d["zone_m"] = float(min(c["L"], cz.DRIVEWAY_MAX) if d["leg"] == "WB" else c["L"])
            d["into_junction"] = float(c["J"])
    det["zone_m_source"] = ("attempt 8 (calibrate_calls.py): per phase, zone length L and reach J past the stop line "
                            "fitted to the field PHASE CALL (events 43/44: call length inside green, clear time of the "
                            "call on at green start), 50 train-day T&A windows")
    (HERE / "detectors.json").write_text(json.dumps(det, indent=1))
    build(HERE, net_file(HERE), HERE / "network" / "detectors.add.xml")
    print({k: (v["L"], v["J"]) for k, v in res["chosen"].items()})


if __name__ == "__main__":
    {"field": field, "sim": sim, "apply": apply}[sys.argv[1]]()
