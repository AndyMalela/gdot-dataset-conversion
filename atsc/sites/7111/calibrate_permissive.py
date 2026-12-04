"""7111 attempt 7, step 1 (train days only): how readily model drivers turn left on the flashing yellow arrow.

    uv run python atsc/sites/7111/calibrate_permissive.py field   -> calibration_zones/permissive_field.json
    uv run python atsc/sites/7111/calibrate_permissive.py sim     -> grid table, chosen value, permissive_sim.json

Why (VALIDATION.md, known misses): at 07:00-10:00 5-7 % of NB left turners cross outside the protected arrow in the
field, 26-37 % in the model. Fewer cars are left for the arrow, so model P1 gaps out early (plan A +20), the SB left
arrow is skipped 13-22 points too often, and the fitted gap time is pushed to 12 s.

Measure: share of left-turn vehicles that cross outside their protected green (+ yellow + 1 s), per window time.
  Field: Step-3 T&A charts (13 train days x 07:00 ... 18:30, 5 min each), count zones ch65 (NB left, P1 chart row 2)
         and ch97 (SB left, P5 chart row 2); one event per vehicle.
  Model: stop-line crossings of NB_L / SB_L, P1 / P5 greens, the hour starting at each window time, 4 train weekdays,
         attempt-6 controller.
Grid: SUMO jmTimegapMinor (minimum time gap a turning driver accepts in front of an oncoming vehicle; default 1 s)
      in {1, 2, 3, 4, 5, 6} s, for all vehicles (vType).
Rule (written before any run): the value with the smallest mean |model - field| share over the 8 window times x 2
movements (windows with >= 10 field vehicles). Nothing here reads gap-out shares or validation-day values.
"""
import json
import statistics as st
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO))
OUT = HERE / "calibration_zones"
GRID = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
MV = {"NB_L": (1, "01.jpg"), "SB_L": (5, "05.jpg")}
N_DAYS = 4


def outside(t, greens):
    return not any(a - 1.0 <= t <= b + 1.0 for a, b in greens)


def field():
    import tna_read
    from exit_split import CACHE, DAYS, TIMES, train_guard
    train_guard(DAYS)
    acc = defaultdict(lambda: [0, 0])
    for day in DAYS:
        for hh in TIMES:
            d = CACHE / f"7111_{day.replace('-', '')}_{hh.replace(':', '')}00_5m_p1234568"
            for mv, (ph, f) in MV.items():
                if not (d / f).exists():
                    continue
                r = tna_read.read(d / f)
                if len(r["rows"]) != 2:
                    continue
                gr = [(a, b) for a, b, s in r["phase_display"] if s in ("g", "G", "Y")]
                v = r["rows"][1]
                acc[(mv, hh)][0] += len(v)
                acc[(mv, hh)][1] += sum(outside(t, gr) for t in v)
    res = {f"{mv} {hh}": {"veh": n, "share": round(k / n, 3) if n else None} for (mv, hh), (n, k) in sorted(acc.items())}
    OUT.mkdir(exist_ok=True)
    (OUT / "permissive_field.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print("field", k, v)


def job(args):
    day, gap = args
    from atsc.sim.episode import run_window
    from atsc.sim.signal import actuated_from_site
    cal = json.loads((HERE / "sim.json").read_text())
    vt = dict(cal.get("vtype", {}), jmTimegapMinor=gap)
    r = run_window(HERE, day, 6.5, 20.0, actuated_from_site(HERE), mode="plan", seed=1, vtype=vt)
    sig = json.loads((HERE / "signal.json").read_text())
    out = {}
    for mv, (ph, _) in MV.items():
        y = sig["phases"][str(ph)]["yellow"]
        gr = [(g["start"], g["end"] + y) for g in r["greens"] if g["phase"] == ph and g["end"] == g["end"]]
        for t in r["crossings"].get(mv, []):
            h = int(t // 1800) * 1800                # half-hour bins; matched to the window times below
            out.setdefault((mv, h), [0, 0])
            out[(mv, h)][0] += 1
            out[(mv, h)][1] += outside(t, gr)
    return gap, out


def sim():
    from validate import days
    from exit_split import TIMES
    f = json.loads((OUT / "permissive_field.json").read_text())
    ds = [str(d) for d in days("train")][1::7][:N_DAYS]
    acc = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    with ProcessPoolExecutor(min(22, len(GRID) * len(ds))) as pool:
        for gap, out in pool.map(job, [(d, g) for g in GRID for d in ds]):
            for k, (n, o) in out.items():
                acc[gap][k][0] += n
                acc[gap][k][1] += o
    res = {"days": ds, "grid": GRID, "per_gap": {}, "error": {}}
    for gap in GRID:
        rows, errs = {}, []
        for mv in MV:
            for hh in TIMES:
                t0 = int(hh[:2]) * 3600 + int(hh[3:]) * 60
                n = acc[gap][(mv, t0)][0] + acc[gap][(mv, t0 + 1800)][0]
                o = acc[gap][(mv, t0)][1] + acc[gap][(mv, t0 + 1800)][1]
                s = o / n if n else None
                fv = f.get(f"{mv} {hh}", {})
                rows[f"{mv} {hh}"] = {"model": None if s is None else round(s, 3), "field": fv.get("share"), "model_veh": n}
                if s is not None and fv.get("veh", 0) >= 10:
                    errs.append(abs(s - fv["share"]))
        res["per_gap"][str(gap)] = rows
        res["error"][str(gap)] = round(st.mean(errs), 3)
        print(f"jmTimegapMinor {gap}: mean |diff| {res['error'][str(gap)]}  "
              + "  ".join(f"{k}:{v['model']}/{v['field']}" for k, v in rows.items()))
    res["chosen"] = min(GRID, key=lambda g: res["error"][str(g)])
    print("chosen", res["chosen"])
    (OUT / "permissive_sim.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"field": field, "sim": sim}[sys.argv[1]]()
