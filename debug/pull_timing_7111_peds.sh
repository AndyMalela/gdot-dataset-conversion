#!/bin/bash
# 7111 Step 5b: pedestrian intervals + min greens with tools/atspm_timing.py (as 137: 3 train days, hours 6-21)
cd /home/andy/Downloads/GDOT
until grep -q DONE debug/pull_tna_7111_night.log; do sleep 60; done
uv run python tools/atspm_timing.py 7111 --date 2026-09-10 2026-09-24 2026-10-07 --hours 6-21 --sleep 5
echo "DONE $(date)"
