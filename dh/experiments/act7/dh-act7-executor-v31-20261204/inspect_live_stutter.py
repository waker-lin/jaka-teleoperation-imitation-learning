import json,os
from pathlib import Path
from collections import Counter
import numpy as np
workers=[]
for proc in Path('/proc').iterdir():
 if not proc.name.isdigit():continue
 try:
  args=[x.decode(errors='replace') for x in (proc/'cmdline').read_bytes().split(b'\0') if x]
  if args and Path(args[0]).name=='jaka_servo_worker':workers.append((proc,args))
 except OSError:pass
if len(workers)==1:
 p,argv=workers[0];print('LIVE_WORKER_ARGV',json.dumps(argv));print('LIVE_WORKER_CWD',os.readlink(p/'cwd'))
 path=Path(argv[argv.index('--cycle-telemetry-file')+1])
else:
 files=list((Path.home()/'data/jaka_dh_episodes').glob('session_*/control/*.native_cycles.jsonl'))
 path=max(files,key=lambda p:p.stat().st_mtime_ns);print('LATEST_SESSION_LOG',path)
control=path.parent
runtime=control.parent/'runtime.yaml'
if runtime.exists():
 import yaml
 d=yaml.safe_load(runtime.read_text())['runtime'];print('ACTUAL_CONFIG', {k:d.get(k) for k in ('worker','config','run_output_joint_velocity_limits_rad_s','native_control_cpu','native_control_realtime_priority')})
with path.open('rb') as f:
 f.seek(0,2);size=f.tell();f.seek(max(0,size-6000000));lines=f.read().splitlines()
rows=[]
for line in lines:
 try:rows.append(json.loads(line))
 except ValueError:continue
print('LIVE_NATIVE_TAIL_ROWS',len(rows),'EVENTS',dict(Counter(r.get('output_event') for r in rows)))
for key in ('command_duration_ns','completion_lateness_ns','generator_heartbeat_age_ns'):
 v=np.array([r[key] for r in rows if isinstance(r.get(key),(int,float))]);print('LIVE_STAT',key,dict(p99=float(np.percentile(v,99)),max=float(v.max())))
print('LIVE_CONTROLLER', {k:rows[-1].get(k) for k in ('controller_error_code','controller_collision','controller_emergency_stop','controller_powered_on','controller_enabled')})
for ep in control.glob('*.events.jsonl'):
 with ep.open('rb') as f:
  f.seek(0,2);f.seek(max(0,f.tell()-6000000));lines=f.read().splitlines()
 ev=[]
 for line in lines:
  try:ev.append(json.loads(line))
  except ValueError:continue
 print('LIVE_PYTHON_EVENTS',len(ev),dict(Counter(r.get('reason') for r in ev)))
 print('LIVE_LAST_EVENT',{k:ev[-1].get(k) for k in ('reason','arm_clutch_state','active_arm_fault','active_hand_fault','ik_rejection_reason','ik_computation_ms','control_tick_wall_ms')})
