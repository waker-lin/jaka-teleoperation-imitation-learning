import json,os
from pathlib import Path
root=Path.home()/'projects/jaka-edg8ms-capture-validated-20261126';raw=Path.home()/'data/jaka_dh_episodes'
paths=sorted(raw.glob('session_*/session.json'),key=lambda p:p.stat().st_mtime_ns,reverse=True)[:5]
for sp in paths:
 s=json.loads(sp.read_text());session=sp.parent
 print('SESSION',session.name,json.dumps({k:s.get(k) for k in ('status','robot_returncode','stop_reason','native_outcome','native_worker_path')}))
 runtime=session/'runtime.yaml'
 if runtime.exists():
  import yaml
  d=yaml.safe_load(runtime.read_text()).get('runtime',{})
  print('ACTUAL_RUNTIME',json.dumps({k:d.get(k) for k in ('config','worker','run_output_joint_velocity_limits_rad_s','bounded_run_output_joint_velocity_limits_rad_s','native_control_cpu','native_control_realtime_priority')}))
 for mpath in (session/'control').glob('*.native_metrics.json'):
  try:m=json.loads(mpath.read_text())
  except (OSError,ValueError) as error:
   print('MALFORMED_NATIVE_METRICS',str(mpath),str(error),mpath.read_text()[:600]);continue
  keys=('outcome','error_code','hard_timing_misses','missed_deadlines','maximum_tracking_difference_rad_per_joint','configured_control_cpu','configured_control_realtime_priority','controller_health_monitor_async','controller_health_monitor_failure')
  selected={k:m.get(k) for k in keys}
  selected.update({k:v for k,v in m.items() if any(token in k.lower() for token in ('backpressure','tracking_stall','tracking_lead','output_acceleration_hold','transport_symptom')) and not isinstance(v,(list,dict))})
  print('NATIVE_METRICS',json.dumps(selected))
 for mpath in (session/'control').glob('*.json'):
  if 'native_metrics' in mpath.name:continue
  try:m=json.loads(mpath.read_text())
  except (OSError,ValueError):continue
  if not isinstance(m,dict):continue
  if m.get('schema_version')=='quest_jaka_physical_gate.v1':
   keys=('stop_reason','shared_config','transport_hz','servo_period_ms','run_output_joint_velocity_limits_rad_s','arm_clutch_pause_count','quest_input_recovery_count','quest_input_recovery_timeout_count','true_output_hold_count','recoverable_output_acceleration_hold_count','transport_symptom_reason')
   print('PYTHON_METRICS',json.dumps({k:m.get(k) for k in keys}))
 log=session/'control/teleop.stdout.txt'
 if log.exists():print('TELEOP_TAIL',session.name,'\n'.join(log.read_text(errors='replace').splitlines()[-18:]))
print('SELECTED_WORKER', (Path.home()/'.cache/embodied-hand-lab/health-repair-20261127-selected.json').read_text())
found=[]
for proc in Path('/proc').iterdir():
 if not proc.name.isdigit():continue
 try:
  cmd=[x.decode(errors='replace') for x in (proc/'cmdline').read_bytes().split(b'\0') if x]
  if not cmd:continue
  first=Path(cmd[0]).name
  if not (first.startswith('python') or first=='jaka_servo_worker'):continue
  if not any(any(token in arg for token in ('jaka_servo_worker','quest_jaka','collect_easy_ready','act_dh_physical_rollout','shadow_model','capture_model')) for arg in cmd):continue
  found.append(dict(pid=int(proc.name),cmd=cmd,cwd=os.readlink(proc/'cwd')))
 except (OSError,PermissionError):continue
print('LIVE_CONTROL_PROCESSES',json.dumps(found))
