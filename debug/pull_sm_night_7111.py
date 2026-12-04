"""7111 attempt-6 evidence: per-cycle Split Monitor at night (train days only): plan E 22:00-24:00, plan F 00:30-03:30."""
import subprocess, sys, json
sys.path.insert(0, "atsc/sites/7111")
from exit_split import DAYS
for d in DAYS:
    for a, b in (("10:00 PM", "11:59 PM"), ("12:30 AM", "03:30 AM")):
        for k in range(3):
            r = subprocess.run(["uv", "run", "python", "debug/fetch_sm_window.py", "7111", d, a, b], capture_output=True, text=True)
            if r.returncode == 0 and "Phase_3.jpg" in r.stdout:
                print(d, a, "ok", flush=True); break
            print(d, a, "retry", r.stderr[-200:], flush=True)
