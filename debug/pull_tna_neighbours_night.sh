#!/bin/bash
# 7111 Step 5e: neighbour offsets for plans D, E, F (34, 37, 17): same evening/night train-day windows as 7111's
cd /home/andy/Downloads/GDOT
for d in 2026-09-02 2026-09-15 2026-09-23 2026-10-06; do
 for t in 20:30 23:00 04:00; do
  for s in 7110 7112; do
   for k in 1 2 3 4; do
    out=$(timeout 1800 uv run python -c "
import sys,datetime as dt; sys.path.insert(0,'tools/lanecheck')
from tna_fetch import fetch
d=fetch('$s', dt.datetime.strptime('${d}T${t}','%Y-%m-%dT%H:%M'), 5, phases='2,6,4,8')
print('N', len(list(d.glob('*.jpg'))), flush=True)
" 2>&1 | grep -E "^N" )
    n=${out#N }
    if [ -n "$n" ] && [ "$n" -ge 3 ]; then echo "OK $s $d $t $n"; break; fi
    echo "retry $k $s $d $t got '${out}'"; sleep $((60*k))
   done
  done
 done
done
echo "DONE $(date)"
