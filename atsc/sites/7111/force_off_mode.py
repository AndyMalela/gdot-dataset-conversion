"""7111 attempt 4: which non-coordinated phases the field controller never lets run past their programmed split, per plan.
Same test as atsc/sites/137/force_off_mode.py (GDOT Split Monitor, train weekdays, 0.5 s tolerance), applied per
(phase, plan) instead of per phase: 7111's plans differ (e.g. P1 runs past its split in plan A, never in plan E).

    uv run python atsc/sites/7111/force_off_mode.py     -> force_off.json, table; floating_force_off written into each
                                                           plan of signal.json

Fixed force-offs (engine default) let a phase that started early run to its fixed point in the cycle, i.e. past its
split. Floating force-offs cap the green at split - yellow - red. Rule (written before any run with it): a phase gets
a floating force-off in a plan when its 85th-percentile split is <= split + 0.5 s in EVERY train-day band of that plan
where it was served (skip < 100 %); otherwise it keeps the fixed force-off. Coordinated phases are not affected.
Nothing here reads gap-out shares or any validation-day value.
"""
import csv
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
TOL = 0.5


def main():
    sig = json.loads((HERE / "signal.json").read_text())
    sp = json.loads((HERE / "split.json").read_text())
    lo, hi = sp["sets"]["train"]["from"], sp["sets"]["train"]["to"]
    no2 = {p["plan_no"]: k for k, p in sig["plans"].items()}
    g = defaultdict(list)
    for r in csv.DictReader(open(REPO / "intersections/7111/timing/splitstats_7111.csv")):
        if r["check"] != "ok" or not lo <= r["date"] <= hi or r["date"] in sp["holidays"]:
            continue
        if r["plan_no"] not in no2 or not r["p85_split_s"] or float(r["skip_pct"] or 0) >= 100:
            continue
        plan, q = no2[r["plan_no"]], int(r["phase"])
        if q in sig["plans"][plan]["coordinated"] or str(q) not in sig["plans"][plan]["splits"]:
            continue
        g[(q, plan)].append((float(r["avg_split_s"]), float(r["p85_split_s"]), sig["plans"][plan]["splits"][str(q)]))
    floating = defaultdict(list)
    print("| phase | plan | split s | train bands | median avg split | median p85 split | bands with p85 > split + 0.5 s | mode |")
    print("|---|---|---|---|---|---|---|---|")
    for (q, plan), v in sorted(g.items()):
        n_over = sum(p85 > s + TOL for _, p85, s in v)
        if n_over == 0:
            floating[plan].append(q)
        print(f"| P{q} | {plan} | {v[0][2]} | {len(v)} | {st.median(a for a, _, _ in v):.1f} | "
              f"{st.median(p for _, p, _ in v):.1f} | {n_over} | {'floating' if n_over == 0 else 'fixed'} |")
    for k, p in sig["plans"].items():
        p["floating_force_off"] = sorted(floating.get(k, []))
    sig["notes"]["force_off"] = ("attempt 4 (force_off_mode.py): floating force-off per plan for phases whose p85 split "
                                 "never exceeded split + 0.5 s on train-day bands; others fixed")
    (HERE / "signal.json").write_text(json.dumps(sig, indent=1))
    (HERE / "force_off.json").write_text(json.dumps(
        {"source": "force_off_mode.py (docstring)", "floating": {k: sorted(v) for k, v in floating.items()},
         "bands": {f"P{q} {pl}": len(v) for (q, pl), v in g.items()}}, indent=1))
    print("floating:", {k: sorted(v) for k, v in sorted(floating.items())})


if __name__ == "__main__":
    main()
