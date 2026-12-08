import json,sys
from pathlib import Path
import numpy as np
root=Path.home()/'projects/jaka-edg8ms-capture-validated-20261126'
sys.path[:0]=[str(root/'src'),str(root/'tools')]
from act_physical_rollout import _runtime_values
run=Path.home()/'data/jaka_trial_20261201/act7_train/shadow-live-AZDu2Iq8'
session=next((run/'capture').glob('session_*'))
import os
os.chdir(root)
_,cfg=_runtime_values(session/'runtime.yaml')
print('STARTUP_TOLERANCE_RAD',cfg.raw['hardware_adapter']['startup_alignment_tolerance_rad'])
p=json.loads(next(s for s in (run/'predictions.jsonl').open() if s.strip()))
rows=session/'control/act_dh.native_cycles.jsonl'
n=None
for s in rows.open():
 r=json.loads(s)
 if isinstance(r.get('measured_joint_rad'),list):n=r;break
q=np.array(n['measured_joint_rad']);chunk=np.array(p['action_chunk_raw'])
print('INITIAL_JOINTS_RAD',q.tolist())
print('MODEL_INPUT_STATE',p['state'])
print('FIRST_PREDICTED_ACTION',chunk[0].tolist())
print('FIRST_STEP_DELTA_DEG',np.rad2deg(chunk[0,:6]-q).round(3).tolist())
print('FIRST_8_MAX_DELTA_RAD',np.max(np.abs(chunk[:8,:6]-q),axis=1).round(5).tolist())
for s in sorted((Path.home()/'data/jaka_dh_episodes').glob('session_20261129_*'))[-6:]:
 d=json.loads((s/'session.json').read_text());eps=[]
 for e in sorted((s/'episodes').glob('*')):
  qp=e/'quality.json';q=json.loads(qp.read_text()) if qp.exists() else {}
  eps.append(dict(episode=e.name,status=q.get('episode_status'),valid_samples=q.get('valid_samples'),samples=q.get('samples')))
 print('RECENT_CAPTURE',json.dumps(dict(session=s.name,robot_returncode=d.get('robot_returncode'),stop_reason=d.get('stop_reason'),episodes=eps)))
