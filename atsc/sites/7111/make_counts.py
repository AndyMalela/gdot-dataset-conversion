"""7111 Step 5d (MODEL_LOG.md, rule written 2026-11-30 before computing): model count table with the shared lanes split.

    uv run python atsc/sites/7111/make_counts.py   -> intersections/7111/counts/tmc_7111_5min_split.csv, right_shares.json

Shares:
  EB (Collier) through = 0.135 of EB_TR, WB (driveway) through = 0.31 of WB_TR   (Step 3)
  NB right share by hour = sum(EXIT_EB_T - SB_L - 0.135 EB_TR) / sum(NB_T)       (train days, complete bins)
  SB right share by hour = sum(EXIT_WB_T - NB_L - 0.31 WB_TR) / sum(SB_T)
  hours with < 50 NB_T (SB_T) per day or a share < 0 take the all-day pooled share (listed).
Split per bin by cumulative rounding over the day (totals keep the share; nothing added or removed).
Test-day rows: the shares never read them; their split rows are written with the same shares (values not looked at).
"""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
C = REPO / "intersections/7111/counts"
EB_T_SHARE, WB_T_SHARE = 0.135, 0.31
MIN_PER_DAY = 50


def train_days():
    sp = json.loads((HERE / "split.json").read_text())
    lo, hi = sp["sets"]["train"]["from"], sp["sets"]["train"]["to"]
    ok = set()
    for r in csv.DictReader(open(C / "daily_summary.csv")):
        if lo <= r["date"] <= hi and r["date"] not in sp["holidays"] and (
                r["status"] == "ok" or (r["status"] == "partial" and float(r["outage_pct"]) <= 10)):
            ok.add(r["date"])
    return ok, sp


def shares(rows, days):
    num = {k: defaultdict(float) for k in ("NB", "SB")}
    den = {k: defaultdict(float) for k in ("NB", "SB")}
    nd = defaultdict(set)
    for r in rows:
        if r["date"] not in days or r["status"] != "ok":
            continue
        h = int(r["time"][:2])
        v = {k: float(r[k]) for k in ("EB_L", "EB_TR", "WB_L", "WB_TR", "NB_L", "NB_T", "SB_L", "SB_T",
                                       "EXIT_EB_T", "EXIT_WB_T")}
        num["NB"][h] += v["EXIT_EB_T"] - v["SB_L"] - EB_T_SHARE * v["EB_TR"]
        den["NB"][h] += v["NB_T"]
        num["SB"][h] += v["EXIT_WB_T"] - v["NB_L"] - WB_T_SHARE * v["WB_TR"]
        den["SB"][h] += v["SB_T"]
        nd[h].add(r["date"])
    out, replaced = {}, {}
    for k in ("NB", "SB"):
        pooled = sum(num[k].values()) / sum(den[k].values())
        out[k] = {"pooled": pooled, "hourly": {}}
        for h in range(24):
            per_day = den[k][h] / max(1, len(nd[h]))
            s = num[k][h] / den[k][h] if den[k][h] else None
            if s is None or per_day < MIN_PER_DAY or s < 0:
                replaced[f"{k} {h:02d}"] = {"share": None if s is None else round(s, 3), "per_day": round(per_day)}
                s = pooled
            out[k]["hourly"][h] = s
    return out, replaced


def main():
    rows = list(csv.DictReader(open(C / "tmc_7111_5min.csv")))
    days, sp = train_days()
    sh, replaced = shares(rows, days)
    # bootstrap over days for the pooled shares
    rng = random.Random(7111)
    dl = sorted(days)
    by_day = defaultdict(list)
    for r in rows:
        if r["date"] in days:
            by_day[r["date"]].append(r)
    boot = {"NB": [], "SB": []}
    for _ in range(500):
        pick = [rng.choice(dl) for _ in dl]
        rr = [r for d in pick for r in by_day[d]]
        s, _ = shares(rr, set(pick))
        for k in boot:
            boot[k].append(s[k]["pooled"])
    ci = {k: (round(sorted(v)[12], 3), round(sorted(v)[487], 3)) for k, v in boot.items()}

    cols = ["EB_L", "EB_T", "EB_R", "WB_L", "WB_T", "WB_R", "NB_L", "NB_T", "NB_R", "SB_L", "SB_T", "SB_R"]
    cum = defaultdict(float)
    done = defaultdict(int)
    out = []
    for r in rows:
        o = {"date": r["date"], "weekday": r["weekday"], "time": r["time"], "status": r["status"]}
        if r["status"] != "ok":
            o.update({c: "" for c in cols})
            out.append(o)
            continue
        h = int(r["time"][:2])

        def split(src, share, key):
            n = int(r[src])
            cum[(r["date"], key)] += share * n
            k = round(cum[(r["date"], key)]) - done[(r["date"], key)]
            k = max(0, min(n, k))
            done[(r["date"], key)] += k
            return k, n - k
        eb_t, eb_r = split("EB_TR", EB_T_SHARE, "EBT")
        wb_t, wb_r = split("WB_TR", WB_T_SHARE, "WBT")
        nb_r, nb_t = split("NB_T", sh["NB"]["hourly"][h], "NBR")
        sb_r, sb_t = split("SB_T", sh["SB"]["hourly"][h], "SBR")
        o.update({"EB_L": r["EB_L"], "EB_T": eb_t, "EB_R": eb_r, "WB_L": r["WB_L"], "WB_T": wb_t, "WB_R": wb_r,
                  "NB_L": r["NB_L"], "NB_T": nb_t, "NB_R": nb_r, "SB_L": r["SB_L"], "SB_T": sb_t, "SB_R": sb_r})
        o["total"] = sum(int(o[c]) for c in cols)
        out.append(o)
    with open(C / "tmc_7111_5min_split.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date", "weekday", "time"] + cols + ["total", "status"])
        w.writeheader()
        w.writerows(out)
    res = {"rule": "MODEL_LOG.md Step 5d", "eb_through_share": EB_T_SHARE, "wb_through_share": WB_T_SHARE,
           "nb_right_share": {"pooled": round(sh["NB"]["pooled"], 3), "ci95_days": ci["NB"],
                              "hourly": {h: round(v, 3) for h, v in sh["NB"]["hourly"].items()}},
           "sb_right_share": {"pooled": round(sh["SB"]["pooled"], 3), "ci95_days": ci["SB"],
                              "hourly": {h: round(v, 3) for h, v in sh["SB"]["hourly"].items()}},
           "replaced_hours": replaced, "train_days": len(days)}
    (C / "right_shares.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("nb_right_share", "sb_right_share", "replaced_hours")}, indent=0))


if __name__ == "__main__":
    main()
