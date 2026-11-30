"""7111 Step 5e: offsets of the neighbour signals relative to 7111, from GDOT's Timing & Actuation charts taken in the
same 5-min windows (train days), as atsc/sites/137/neighbour138/offset_138.py did for 137/138.

    uv run python atsc/sites/7111/offsets.py      -> neighbour<id>/offsets.json; offset_s written into their signal.json

Reference: the END of the coordinated Peachtree green that feeds 7111 — 7110 P2 (southbound, towards 7111) and
7112 P6 (northbound, towards 7111) — against the end of the same direction's green at 7111 (P2 resp. P6). The field
controller ends coordinated greens at a fixed point in the cycle, so per window:
    delta = (end_nb - end_7111) mod C, nearest pair; per plan the circular mean over windows.
The neighbour's absolute offset in the engine (7111's plans at absolute offset 0):
    offset_nb = (fo_7111 + delta - fo_nb) mod C,   fo = force-off position of that phase in its own cycle.
The other direction's delta is reported as a check (both should give the same offset when the model's force-off
structure matches the field).
Charts: 7111 = tools/cache/tna_lanecheck/7111_*_5m_p1234568 (02 = P2, 06 = P6); neighbours = *_5m_p2648
(01 = P2, 03 = P6). Train days only.
"""
import datetime as dt
import json
import math
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO))
import tna_read  # noqa: E402
from atsc.sim.demand import schedule  # noqa: E402
from exit_split import CACHE, DAYS, TIMES, train_guard  # noqa: E402
from controller_from_tna import NIGHT  # noqa: E402

FEED = {"7110": 2, "7112": 6}
F7111 = {2: "02", 6: "06"}
FNB = {2: "01", 6: "03"}


def fo(sig, plan, phase):
    p = sig["plans"][plan]
    rings = p.get("rings") or sig["rings"]
    for ring, groups in rings.items():
        t = 0.0
        for g in groups:
            for q in g:
                t += p["splits"].get(str(q), p["splits"].get(q, 0))
                if q == phase:
                    ph = sig["phases"][str(phase)]
                    return t - ph["yellow"] - ph["red"]
    raise KeyError(phase)


def green_ends(path):
    disp = tna_read.read(path)["phase_display"]
    out = []
    for i, (a, b, s) in enumerate(disp):
        if s in ("G", "g") and i + 1 < len(disp) and disp[i + 1][2] == "Y" and b < 299:
            # whole green (incl. the darker start) must be longer than 5 s
            j, g0 = i, a
            while j > 0 and disp[j - 1][2] in ("G", "g"):
                j -= 1
                g0 = disp[j][0]
            if b - g0 > 5:
                out.append(b)
    return out


def main():
    train_guard(DAYS + [d for d, _ in NIGHT])
    s11 = json.loads((HERE / "signal.json").read_text())
    for nb, ph in FEED.items():
        snb = json.loads((HERE / f"neighbour{nb}" / "signal.json").read_text())
        per = defaultdict(lambda: defaultdict(list))
        for day, hh in [(d, t) for d in DAYS for t in TIMES] + NIGHT:
            if True:
                tag = f"{day.replace('-', '')}_{hh.replace(':', '')}00"
                d11, dnb = CACHE / f"7111_{tag}_5m_p1234568", CACHE / f"{nb}_{tag}_5m_p2648"
                if not (d11 / "06.jpg").exists() or not (dnb / "03.jpg").exists():
                    continue
                st0 = dt.datetime.strptime(f"{day} {hh}", "%Y-%m-%d %H:%M")
                mid = st0.hour * 3600 + st0.minute * 60 + 150
                p11 = [n for t0, n in schedule(s11, st0.date()) if t0 <= mid][-1]
                pnb = [n for t0, n in schedule(snb, st0.date()) if t0 <= mid][-1]
                if p11 not in s11["plans"] or pnb not in snb["plans"]:
                    continue
                if s11["plans"][p11]["plan_no"] != snb["plans"][pnb]["plan_no"]:
                    print(f"{nb} {tag}: plan numbers differ ({p11} {s11['plans'][p11]['plan_no']} vs {pnb}), skipped")
                    continue
                C = s11["plans"][p11]["cycle"]
                for q in (2, 6):
                    e11 = green_ends(d11 / f"{F7111[q]}.jpg")
                    enb = green_ends(dnb / f"{FNB[q]}.jpg")
                    for x in e11:
                        if enb:
                            y = min(enb, key=lambda v: abs(((v - x + C / 2) % C) - C / 2))
                            per[(p11, pnb)][q].append((y - x) % C)
        rows, offs = [], {}
        for (p11, pnb), by in sorted(per.items()):
            C = s11["plans"][p11]["cycle"]
            res = {}
            for q, ds in by.items():
                ang = [2 * math.pi * x / C for x in ds]
                mean = math.atan2(sum(map(math.sin, ang)), sum(map(math.cos, ang)))
                delta = (mean * C / (2 * math.pi)) % C
                spread = st.pstdev([((x - delta + C / 2) % C) - C / 2 for x in ds]) if len(ds) > 1 else None
                off = (fo(s11, p11, q) + delta - fo(snb, pnb, q)) % C
                res[q] = (len(ds), round(delta, 1), None if spread is None else round(spread, 1), round(off, 1))
            if ph in res:
                offs[pnb] = res[ph][3]
            rows.append({"plan_7111": p11, "plan_nb": pnb, "cycle": C,
                         **{f"P{q}": {"pairs": v[0], "delta_s": v[1], "spread_s": v[2], "offset_s": v[3]}
                            for q, v in res.items()}})
        (HERE / f"neighbour{nb}" / "offsets.json").write_text(json.dumps(
            {"source": "offsets.py (docstring)", "feeding_phase": ph, "offset_s": offs, "rows": rows}, indent=1))
        for k, p in snb["plans"].items():
            if k in offs:
                p["offset_s"] = offs[k]
        snb["notes"]["offsets"] = (f"offsets.py: P{ph} green end vs 7111 P{ph}, same T&A windows, train days; plans "
                                   f"without a measurement: {sorted(set(snb['plans']) - set(offs))} -> offset 0 (ASSUMPTION)")
        for k, p in snb["plans"].items():
            p.setdefault("offset_s", 0.0)
        (HERE / f"neighbour{nb}" / "signal.json").write_text(json.dumps(snb, indent=1))
        print(f"== {nb} (feeding phase P{ph})")
        for r in rows:
            print(" ", r)


if __name__ == "__main__":
    main()
