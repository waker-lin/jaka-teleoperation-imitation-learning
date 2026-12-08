"""Replay observed inference latencies to check update-rate scheduling headroom.
This is a timing replay, not a claim of measured 10Hz GPU live performance.
"""
import json
from pathlib import Path
import numpy as np
from shadow_tap import SOURCE_INTERVAL_SEC
from dh_act_boundary import MAX_POLICY_AGE_NS
base=Path.home()/'data/jaka_trial_20261201/act7_train'
report=[]
for name in ('U64auOku','HOnDWVN5','VVhD74vy'):
 rows=[json.loads(s) for s in (base/('shadow-live-'+name)/'predictions.jsonl').read_text().splitlines()]
 latency=np.resize(np.array([r['input_age_at_output_ms'] for r in rows]),120)
 def replay(interval_ms):
  inputs=np.arange(120)*interval_ms;arrivals=inputs+latency
  ticks=np.arange(arrivals[0],min(arrivals[-1],10000),1000/30)
  ages=[]
  for tick in ticks:
   available=np.where(arrivals<=tick)[0]
   if len(available):ages.append(tick-inputs[available[-1]])
  return dict(expired_ticks=int(sum(a>MAX_POLICY_AGE_NS/1e6 for a in ages)),maximum_age_ms=float(max(ages)))
 old=replay(200);new=replay(SOURCE_INTERVAL_SEC*1000)
 assert new['expired_ticks']==0,(name,new)
 report.append(dict(source_run=name,old_5hz=old,new_10hz=new,latency_max_ms=float(latency.max())))
print('RECORDED_LATENCY_TIMING_REPLAY=PASS',json.dumps(report))
(base/'dh-act7-shadow/update_rate_replay.json').write_text(json.dumps(dict(semantics='Recorded latency replay; live 10Hz performance still requires measurement',results=report),indent=2))
