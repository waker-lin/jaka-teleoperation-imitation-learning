"""Exercise real EDG wire + native fake backend. Hardware flag explicitly forbidden."""
import json,os,sys,tempfile,threading,time
from pathlib import Path
import numpy as np
from unittest.mock import patch
import act_dh_physical_rollout as ex
ROOT=ex.ROOT
selected=json.loads((Path.home()/'.cache/embodied-hand-lab/health-repair-20261127-selected.json').read_text())
os.chdir(ROOT)
original=ex._native_arguments

def dry_args(*a,**kw):
 args=original(*a,**kw);args.remove('--hardware');args[args.index('--mode')+1]='joint-teleop-dry-run'
 for key in ('--control-cpu','--control-realtime-priority'):
  i=args.index(key);del args[i:i+2]
 assert '--hardware' not in args and 'joint-teleop-dry-run' in args
 return args

for scenario in ('valid','expired'):
 with tempfile.TemporaryDirectory(prefix='dh7-offline-') as tmp:
  p=Path(tmp);control=p/'control';control.mkdir()
  document=ex.load_yaml(ROOT/'configs/data_collection/xrobo_dh8_capture_verified.yaml') if hasattr(ex,'load_yaml') else __import__('yaml').safe_load((ROOT/'configs/data_collection/xrobo_dh8_capture_verified.yaml').read_text())
  document['runtime']['worker']=selected['worker'];cfg=p/'runtime.yaml';cfg.write_text(__import__('yaml').safe_dump(document))
  stop=threading.Event()
  def feed():
   start=time.monotonic()
   while not stop.is_set():
    if scenario=='expired' and time.monotonic()-start>1.:return
    r=dict(input_ns=time.monotonic_ns(),command_authority=False,action_chunk_raw=np.tile([.01,0,0,0,0,0,.5],(60,1)).tolist())
    f=p/'prediction.tmp';f.write_text(json.dumps(r));f.replace(p/'prediction_latest.json');time.sleep(.05)
  t=threading.Thread(target=feed);t.start()
  try:
   with patch.object(ex,'_native_arguments',dry_args),patch.object(ex,'_require_realtime_priority_limit'),patch.object(ex,'_configure_cpu_isolation'),patch.object(ex,'_validate_control_cpu'),patch.dict(os.environ,{'ACT7_SHADOW_DIR':str(p)}),patch.object(sys,'argv',['act_dh_physical_rollout.py','--runtime-config',str(cfg),'--xrobo-raw-log',str(control/'quest.raw.jsonl'),'--dh-gripper']):rc=ex.main()
  finally:stop.set();t.join()
  report=json.loads((p/'execution_summary.json').read_text());metrics=json.loads((control/'act_dh.native_metrics.json').read_text())
  assert metrics['mode']=='quest_joint_teleop_fake',metrics
  assert report['command_count']>0,report
  if scenario=='valid':assert rc==0 and report['outcome']=='duration_complete',report
  else:assert rc==2 and 'expired' in report.get('error',''),report
  assert metrics['error_code']==0,metrics
  print('DH7_OFFLINE_NATIVE_'+scenario.upper()+'=PASS',json.dumps(report),flush=True)
print('DH7_REAL_HARDWARE_COMMANDS_SENT=0')
