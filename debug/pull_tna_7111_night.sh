#!/bin/bash
# 7111 Step 5b: lead/lag and clearances for plans D (19:31-21:47), E (21:47-24), F (00-06): train days only
cd /home/andy/Downloads/GDOT
for d in 2026-09-02 2026-09-15 2026-09-23 2026-10-06; do
 for t in 20:30 23:00 04:00; do
  for k in 1 2 3 4; do
   out=$(timeout 1800 uv run python -c "
import sys,datetime as dt; sys.path.insert(0,'tools/lanecheck')
from tna_fetch import fetch
d=fetch('7111', dt.datetime.strptime('${d}T${t}','%Y-%m-%dT%H:%M'), 5, phases='1,2,3,4,5,6,8')
print('N', len(list(d.glob('*.jpg'))), flush=True)
" 2>&1 | grep -E "^N" )
   n=${out#N }
   if [ "$n" = "7" ]; then echo "OK $d $t"; break; fi
   echo "retry $k $d $t got '${out}'"; sleep $((60*k))
  done
 done
done
echo "DONE $(date)"
