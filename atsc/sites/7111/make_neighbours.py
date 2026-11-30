"""7111 Step 5e: neighbour signals 7110 (Brighton, north) and 7112 (Palisades, south) as Peachtree-only signals.

    uv run python atsc/sites/7111/make_neighbours.py          -> atsc/sites/7111/neighbour7110/, neighbour7112/,
                                                                  neighbours.json
    (offsets are added by offsets.py once the neighbours' T&A windows are read)

Scope (MODEL_LOG Step 4): the neighbours only hold and release Peachtree through traffic. Their side streets carry no
traffic in the model, so their side phases cannot be actuated; they are run PRETIMED with the time the field gives them:
  side-phase time per cycle = median over train days of GDOT's average split x (1 - skip share)   (Split Monitor,
                              per controller plan number; bands with ok checks)
  barrier group B (side street) = max(ring 1: P3 + P4, ring 2: P7 + P8)
  P2 = C - group B - P1,  P6 = C - group B - P5     (coordinated Peachtree phases take the rest of the cycle)
A side phase whose time is below its yellow + red + 1 s cannot be shown: its time goes to the Peachtree phase of its ring.
Every phase with time runs to its force-off (recall + max recall); the cycle and plan schedule are GDOT's.
ASSUMPTION / DEVIATION (disclosed): cycle-to-cycle variation of the neighbours' side phases (gap-outs, skips) is replaced
by their average.
"""
import csv
import json
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
NB = {"7110": {"nb_in": "P11_nb", "sb_in": "PN_in"}, "7112": {"nb_in": "PS_in", "sb_in": "P11_sb"}}


def train_filter():
    sp = json.loads((HERE / "split.json").read_text())
    lo, hi = sp["sets"]["train"]["from"], sp["sets"]["train"]["to"]
    return lambda d: lo <= d <= hi and d not in sp["holidays"]


def build(sid):
    T = REPO / f"intersections/{sid}/timing"
    tp = json.loads((T / f"timing_plan_{sid}.json").read_text())
    clr = json.loads((T / "clearance.json").read_text())
    is_train = train_filter()
    # plan number <-> letter (bands with ok checks), and effective side-phase time per plan number
    bands = defaultdict(list)
    eff = defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader(open(T / f"splitstats_{sid}.csv")):
        if r["phase"] in ("2", "6"):
            bands[r["date"]].append((r["band_start"], r["band_end"], r["plan_no"]))
        if is_train(r["date"]) and r["check"] == "ok" and r["avg_split_s"] not in ("", None):
            eff[r["plan_no"]][int(r["phase"])].append(float(r["avg_split_s"]) * (1 - float(r["skip_pct"] or 0) / 100))
    hm = lambda t: int(t[:2]) * 60 + int(t[3:])  # noqa: E731

    def plan_no_of(date, a, b):
        mid = (hm(a) + hm(b)) / 2
        hit = [no for x, y, no in bands.get(date, []) if hm(x) <= mid < hm(y)]
        return hit[0] if hit else ""
    letter_of = defaultdict(Counter)
    rows = list(csv.DictReader(open(T / f"plans_{sid}.csv")))
    for r in rows:
        if r["kind"] == "plan" and r["plan"] in tp["plans"] and tp["plans"][r["plan"]].get("checks") == ["ok"]:
            letter_of[plan_no_of(r["date"], r["start"], r["end"])][r["plan"]] += 1
    no2letter = {no: c.most_common(1)[0][0] for no, c in letter_of.items() if no}
    Y = {q: float(clr["yellow"].get(str(q), 3.5)) for q in range(1, 9)}
    R = {q: float(clr["red_clear"].get(str(q), 2.0)) for q in range(1, 9)}
    plans, notes = {}, {}
    for no, letter in no2letter.items():
        k = f"N{no}"                              # keyed by controller plan number: several numbers can share one
        C = tp["plans"][letter]["cycle_s"]        # letter (same programmed splits, different offsets)
        if not C or no not in eff:
            continue
        t = {q: st.median(eff[no][q]) if eff[no].get(q) else 0.0 for q in (1, 3, 4, 5, 7, 8)}
        moved = []
        for q in list(t):
            if 0 < t[q] < Y[q] + R[q] + 1:
                moved.append(f"P{q} {t[q]:.1f} s")
                t[q] = 0.0
        gb = max(t[3] + t[4], t[7] + t[8])
        sp = {1: t[1], 3: t[3], 4: gb - t[3], 5: t[5], 7: t[7], 8: gb - t[7]}
        sp[2] = C - gb - sp[1]
        sp[6] = C - gb - sp[5]
        sp = {q: round(v, 1) for q, v in sp.items() if v > 0}
        plans[k] = {"plan_no": no, "letter": letter, "cycle": C, "splits": sp, "coordinated": [2, 6],
                    "programmed_splits": tp["plans"][letter]["splits_s"]}
        notes[k] = {"side_time_per_cycle_s": {f"P{q}": round(v, 1) for q, v in t.items()},
                    "too_short_moved_to_peachtree": moved,
                    "train_days": {f"P{q}": len(eff[no].get(q, [])) for q in (1, 3, 4, 5, 8)}}
    schedule, skipped = {}, Counter()
    for r in rows:
        no = plan_no_of(r["date"], r["start"], r["end"])
        if f"N{no}" in plans:
            schedule.setdefault(r["date"], []).append([r["start"], f"N{no}"])
        else:
            skipped[(no, r["plan"])] += 1
    canonical = Counter(tuple(map(tuple, v)) for v in schedule.values()).most_common(1)[0][0]
    phases = {str(q): {"min_green": 1.0, "yellow": Y[q], "red": R[q], "ped_min": 0.0, "recall": True,
                       "max_green_free": 0.0} for q in range(1, 9)}
    sig = {"signal": sid, "tls": sid, "rings": {"1": [[1, 2], [3, 4]], "2": [[5, 6], [7, 8]]},
           "phases": phases, "plans": plans, "schedule_by_date": schedule,
           "canonical_schedule": {"weekday": [list(x) for x in canonical]}, "ped_calls_per_h": {},
           "notes": {"scope": "Peachtree-only neighbour of 7111 (MODEL_LOG Step 4/5e): pretimed at field-average side-phase "
                              "time per cycle (make_neighbours.py docstring)", "per_plan": notes,
                     "plan_numbers": no2letter, "schedule_skipped_bands": {f"{a}/{b}": v for (a, b), v in skipped.items()},
                     "clearances": f"clearance.json ({clr.get('window')}); phases not in it: 3.5 s yellow, 2.0 s red "
                                   "(ASSUMPTION, side phases only)", "offsets": "PENDING (offsets.py)"}}
    d = HERE / f"neighbour{sid}"
    (d / "network").mkdir(parents=True, exist_ok=True)
    (d / "signal.json").write_text(json.dumps(sig, indent=1))
    (d / "detectors.json").write_text(json.dumps({"source": "none: Peachtree-only neighbour, pretimed", "tls": sid,
                                                  "stopbar_zone_m": {"value": 12.0}, "approaches": {}, "detectors": []},
                                                 indent=1))
    (d / "movements.json").write_text(json.dumps({"source": "no demand of its own (MODEL_LOG Step 4)", "movements": {},
                                                  "entry_edges": {}}, indent=1))
    (d / "split.json").write_text((HERE / "split.json").read_text())
    allp = sorted(int(q) for q in range(1, 9))
    (d / "sim.json").write_text(json.dumps({"source": "pretimed neighbour: every phase runs to its force-off", "vtype": {},
                                            "step": 0.5, "passage_s": 2.0,
                                            "controller": {"max_recall": {k: allp for k in plans}, "passage_s": {}},
                                            "depart_lane": "sorted"}, indent=1))
    (d / "network" / "detectors.add.xml").write_text("<additional>\n</additional>\n")
    j = {"signal_id": sid, "net_file": "../../network/7111.net.xml", "tls": [sid],
         "approaches": [{"edge": NB[sid]["nb_in"], "label": "NB", "heading_deg": 10},
                        {"edge": NB[sid]["sb_in"], "label": "SB", "heading_deg": 190}]}
    (d / "network" / "junction.json").write_text(json.dumps(j, indent=1))
    pm = {"signal_id": sid, "source": f"GDOT ATSPM approach table (intersections/{sid}/config/approaches.csv): P2 = "
                                      "Peachtree SB, P6 = Peachtree NB; only the Peachtree through movements exist in the 7111 model",
          "phases": [{"phase": 2, "approach": "SB", "move": "T", "type": "protected", "desc": "SR 9 Peachtree SB"},
                     {"phase": 6, "approach": "NB", "move": "T", "type": "protected", "desc": "SR 9 Peachtree NB"}]}
    (T / "phase_map.json").write_text(json.dumps(pm, indent=1))
    print(sid, "plans", {k: (p["plan_no"], p["cycle"], p["splits"]) for k, p in plans.items()})
    print("   skipped bands", dict(skipped))
    print("   canonical", canonical)
    return f"neighbour{sid}"


def main():
    out = [{"dir": build(s), "tls": s} for s in NB]
    (HERE / "neighbours.json").write_text(json.dumps({"signals": out}, indent=1))


if __name__ == "__main__":
    main()
