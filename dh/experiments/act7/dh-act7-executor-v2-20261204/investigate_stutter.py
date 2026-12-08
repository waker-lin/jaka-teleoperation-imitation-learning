import json,re
from pathlib import Path
from collections import Counter
import numpy as np
base=Path.home()/'data/jaka_dh_episodes'
for name in ('session_20261130_011010_211531','session_20261130_011157_212577','session_20261130_011252_213146'):
 root=base/name;print('SESSION',name)
 for path in (root/'control').glob('*.native_metrics.json'):
  text=path.read_text()
  try:m=json.loads(text)
  except ValueError:
   text=re.sub(r'^(\s*"(?:outcome|controller_error_message|controller_health_monitor_failure)":)"(.*)"(,?)$',lambda m:m[1]+json.dumps(m[2])+m[3],text,flags=re.M)
   m=json.loads(text);print('DIAGNOSTIC_JSON_UNESCAPED_STRINGS_NORMALIZED_IN_MEMORY_ONLY')
  keys=[k for k in m if any(t in k for t in ('tracking','target_age','no_progress','rejected','timeout','health','resampler')) and not isinstance(m[k],dict)]
  print('SELECTED_NATIVE_METRICS',json.dumps({k:m[k] for k in keys}))
 paths=list((root/'control').glob('*.native_cycles.jsonl'));rows=[]
 if len(paths)==1:
  for s in paths[0].open():
   try:rows.append(json.loads(s))
   except ValueError:continue
 if not rows:continue
 print('ROW_TRACKING_KEYS',[k for k in rows[0] if any(t in k for t in ('tracking','progress','health','destination','gap'))])
 print('OUTPUT_EVENTS',dict(Counter(r.get('output_event') for r in rows)))
 print('NO_PROGRESS',sum(r.get('no_progress_hold',False) for r in rows),'TRANSITION_LIMITED',sum(r.get('transition_limited',False) for r in rows),'ROWS',len(rows))
 for key in ('completion_lateness_ns','command_duration_ns','health_query_duration_ns','generator_heartbeat_age_ns','destination_gap_rad','selected_progress_rad'):
  values=np.array([r[key] for r in rows if isinstance(r.get(key),(int,float))])
  if len(values):print('CYCLE_STAT',key,'p50',float(np.median(values)),'p99',float(np.percentile(values,99)),'max',float(values.max()))
 for signal in ('measured_joint_rad','emitted_command_rad'):
  vals=[(r['cycle_start_ns'],r[signal]) for r in rows if isinstance(r.get(signal),list)]
  ts=np.array([t for t,q in vals]);q=np.array([q for t,q in vals]);dt=np.diff(ts)/1e9
  delta=(np.diff(q,axis=0)+np.pi)%(2*np.pi)-np.pi;velocity=np.abs(delta)/dt[:,None]
  worst=int(np.unravel_index(np.argmax(velocity),velocity.shape)[0]);print('MAX_SPEED',signal,velocity.max(axis=0).tolist(),'dt_at_worst_ms',float(dt[worst]*1000))
  if signal=='measured_joint_rad':print('WORST_MEASURED_PAIR',vals[worst],vals[worst+1])
 for path in (root/'control').glob('*.events.jsonl'):
  counters=Counter()
  for line in path.open():
   try:r=json.loads(line)
   except ValueError:continue
   for key in ('rejection_reason','reject_reason','hold_reason','continuation_reason','reason','arm_clutch_state','arm_clutch_reason'):
    if r.get(key) is not None:counters[key+':'+str(r[key])]+=1
  print('EVENT_REASONS',dict(counters.most_common(18)))
