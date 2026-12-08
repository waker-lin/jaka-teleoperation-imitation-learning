import json,sys
from pathlib import Path
import numpy as np
p=Path(sys.argv[1]);rows=[json.loads(s) for s in (p/'predictions.jsonl').read_text().splitlines()];cmd=[json.loads(s) for s in (p/'commands.jsonl').read_text().splitlines()]
for field,values in [('inference_ms',[r['inference_ms'] for r in rows]),('output_age_ms',[r['input_age_at_output_ms'] for r in rows]),('input_gap_ms',np.diff([r['input_ns'] for r in rows])/1e6),('command_age_ms',[(r['now_ns']-r['input_ns'])/1e6 for r in cmd])]:
 a=np.array(values);print(field,dict(min=float(a.min()),median=float(np.median(a)),max=float(a.max())))
for i,r in enumerate(rows):print('PRED',i,'relative_ms',round((r['input_ns']-rows[0]['input_ns'])/1e6,2),'latency_ms',round(r['input_age_at_output_ms'],2))
print('LAST_COMMAND',cmd[-1])
for f in (p/'capture').glob('session_*/control/*.native_metrics.json'):
 m=json.loads(f.read_text());print('NATIVE',json.dumps({k:m.get(k) for k in ('outcome','error_code','hard_timing_misses','terminal_timing_fault','controller_error_code','maximum_tracking_difference_rad_per_joint')}))
