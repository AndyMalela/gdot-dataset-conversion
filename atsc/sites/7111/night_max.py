"""7111 attempt-6 evidence (train days only): does GDOT cap the Collier left (P3) at a maximum green at night?

    uv run python atsc/sites/7111/night_max.py      -> table + calibration_zones/night_max.json

Per-cycle Split Monitor dots (debug/pull_sm_night_7111.py: plan E 22:00-24:00 and 00:30-03:30, 13 train days, y axis
0-180 s). Each dot = one cycle: x = time, y = phase duration (green + yellow + red), colour = how it ended (olive gap-out,
blue force-off, red max-out). If force-off/max-out dots of P3 sit at one duration while P4's (the phase before it)
varies, the end is a maximum green, not the cycle's fixed force-off point (which moves with P4's length).
"""
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "tools"))
import atspm_plans as AP  # noqa: E402

YMAX = 180.0


def dots(path):
    rgb = np.asarray(Image.open(path).convert("RGB")).astype(int)
    gray = rgb.mean(2)
    top, bottom, x0, x1 = AP.plot_frame(gray)
    R, G, B = (rgb[top + 1:bottom, x0 + 1:x1, k] for k in range(3))
    masks = {"gap": (G > 110) & (G - B > 60) & (R < 160) & (R > 60),
             "max": (R > 150) & (G < 60) & (B < 60),
             "force": (B > 110) & (R < 80) & (G < 80)}
    out = []
    spp = YMAX / (bottom - top)
    for k, m in masks.items():
        lab, n = ndimage.label(m)
        for i, (sy, sx) in enumerate(ndimage.find_objects(lab), 1):
            if (lab[sy, sx] == i).sum() < 2:
                continue
            yc, xc = (sy.start + sy.stop - 1) / 2, (sx.start + sx.stop - 1) / 2
            out.append((xc / (x1 - x0), round((bottom - (top + 1 + yc)) * spp, 1), k))
    return sorted(out)


def main():
    sp = json.loads((HERE / "split.json").read_text())
    res = defaultdict(list)
    for d in sorted((REPO / "tools/cache/split_window").glob("7111_*")):
        day = d.name.split("_")[1]
        if not sp["sets"]["train"]["from"] <= day <= sp["sets"]["train"]["to"] or day in sp["holidays"]:
            continue
        if "0800PM" in d.name or "AM_07" in d.name or d.name.endswith("0710AM"):
            continue
        win = "E 22-24" if "1000PM" in d.name else "F 00:30-03:30"
        for ph in (3, 4, 8):
            f = d / f"Phase_{ph}.jpg"
            if f.exists():
                res[(win, ph)] += [(day, x, y, k) for x, y, k in dots(f)]
    summary = {}
    for (win, ph), v in sorted(res.items()):
        by = defaultdict(list)
        for _, _, y, k in v:
            by[k].append(y)
        line = {k: {"n": len(ys), "median": round(st.median(ys), 1),
                    "p10_p90": (round(float(np.percentile(ys, 10)), 1), round(float(np.percentile(ys, 90)), 1)),
                    "mode_1s": Counter(round(y) for y in ys).most_common(3)} for k, ys in by.items()}
        summary[f"{win} P{ph}"] = line
        print(win, f"P{ph}", json.dumps(line))
    (HERE / "calibration_zones" / "night_max.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
