"""Bounded DH7 ACT executor using upstream EDG lifecycle and native protections."""
import argparse,json,os,signal,socket,sys,tempfile,time
from pathlib import Path
ROOT=Path.home()/'projects/jaka-edg8ms-capture-validated-20261126'
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tools')]
from act_physical_rollout import _runtime_values,_native_arguments
from quest_jaka_hardware import _wait_status,_require_realtime_priority_limit,_configure_cpu_isolation,_validate_control_cpu
from teleoperation.runtime.arm_only import ArmOnlyRuntime,NativeWorkerProcess
from teleoperation.jaka.quest_adapter import JakaAcceptedJointTargetAdapter
from teleoperation.wire import LatestTargetPublisher,WorkerStatusReceiver,StatusFlags
from dh_act_boundary import select_action,send_action,seed_measured_startup,validate_trial_duration

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--runtime-config',type=Path,required=True);ap.add_argument('--xrobo-sdk');ap.add_argument('--xrobo-raw-log',type=Path,required=True);ap.add_argument('--dh-gripper',action='store_true');args=ap.parse_args()
 run=Path(os.environ['ACT7_SHADOW_DIR']);control=args.xrobo_raw_log.parent
 trial_seconds=validate_trial_duration(os.environ.get('ACT7_TRIAL_DURATION_SEC','10'))
 runtime,cfg=_runtime_values(args.runtime_config)
 if runtime['native_control_realtime_priority']!=10:raise RuntimeError('requires validated realtime priority10')
 _require_realtime_priority_limit(10);_validate_control_cpu(runtime['native_control_cpu']);_configure_cpu_isolation(runtime['native_control_cpu'])
 worker=Path(runtime['worker']);summary={'command_count':0,'outcome':'not_started','mode':'DH7_model_closed_loop','maximum_trial_seconds':trial_seconds}
 summary['run_output_joint_velocity_limits_rad_s']=list(cfg.output_contract.maximum_velocity_rad_s_per_joint)
 native=None;rt=None;adapter=None;dh=None;commands=None;temporary=None
 def interrupt(*_):raise KeyboardInterrupt
 signal.signal(signal.SIGTERM,interrupt);signal.signal(signal.SIGINT,interrupt)
 try:
  temporary=tempfile.TemporaryDirectory(prefix='act_dh7_')
  tmp=Path(temporary.name)
  tmp=Path(tmp);dh_path=tmp/'dh.sock';os.environ['JAKA_DH_TARGET_SOCKET']=str(dh_path)
  os.environ['JAKA_DH_FEEDBACK_CACHE']=str(control/'dh_feedback.cache')
  rt=ArmOnlyRuntime(LatestTargetPublisher(tmp/'target.sock'),WorkerStatusReceiver(tmp/'status.sock'))
  adapter=JakaAcceptedJointTargetAdapter(rt,allow_motion=True)
  argv=_native_arguments(runtime,cfg,tmp/'target.sock',tmp/'status.sock',control/'act_dh.native_metrics.json',trial_seconds+15.)
  argv+=['--cycle-telemetry-file',str(control/'act_dh.native_cycles.jsonl')]
  native=NativeWorkerProcess(worker,argv);native.start();status=_wait_status(rt,native)
  dh=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM);dh.setblocking(False)
  initial=tuple(status.joint_position_rad);wait_deadline=time.monotonic()+10.;start=None;next_tick=time.monotonic();last_status=status
  seed_sequence=seed_measured_startup(adapter,initial)
  summary['startup_seed_rad']=list(initial)
  commands=(run/'commands.jsonl').open('w',buffering=1)
  while start is None or time.monotonic()-start<trial_seconds:
   if native.process.poll() is not None:raise RuntimeError('native worker exited: '+str(native.process.returncode))
   status=rt.latest_status() or last_status;last_status=status;now=time.monotonic_ns()
   if status.error_code or not 0<=now-status.observation_monotonic_ns<=100_000_000:raise RuntimeError('native status error or stale measured joints')
   flags=StatusFlags(status.flags)
   if not flags & StatusFlags.CONNECTED:raise RuntimeError('native worker is not connected')
   startup_acknowledged=bool(flags & StatusFlags.EDG_ACTIVE and flags & StatusFlags.HAS_TARGET and status.last_sequence>=seed_sequence)
   if start is not None and not startup_acknowledged:raise RuntimeError('native startup acknowledgement or EDG-active state lost')
   path=run/'prediction_latest.json'
   if not startup_acknowledged or not path.exists():
    if start is not None or time.monotonic()>wait_deadline:raise RuntimeError('no live model prediction before deadline')
    if not adapter.apply_joint_position(initial):raise RuntimeError('startup hold publication failed')
   else:
    record=json.loads(path.read_text());action,index,raw=select_action(record,now)
    dh_wire_target=send_action(adapter,dh,dh_path,action,observation_ns=record['input_ns'],now_ns=now)
    if start is None:start=time.monotonic();print(f'DH7_MODEL_MOTION_STARTED MAX_DURATION_SEC={trial_seconds:g} VELOCITY_LIMITS_FROM_RUNTIME_CONFIG={summary["run_output_joint_velocity_limits_rad_s"]}',flush=True)
    commands.write(json.dumps(dict(now_ns=now,input_ns=record['input_ns'],chunk_index=index,action=[*action[:6].tolist(),dh_wire_target/1000.],model_action=action.tolist(),dh_wire_target_permille=dh_wire_target,raw_gripper=raw,measured=list(status.joint_position_rad)))+'\n');summary['command_count']+=1
   next_tick+=1/30;delay=next_tick-time.monotonic()
   if delay>0:time.sleep(delay)
   else:next_tick=time.monotonic()
  summary['outcome']='duration_complete';return 0
 except KeyboardInterrupt:summary['outcome']='operator_stop';return 2
 except Exception as e:summary['outcome']='fault';summary['error']=str(e);print('DH7_MODEL_ABORT',str(e),flush=True);return 2
 finally:
  # Preserve upstream order: stop arm first, then finish inference/camera resources in parent.
  if adapter is not None:
   try:adapter.stop()
   except Exception as e:summary['stop_error']=str(e)
  if dh is not None:
   try:dh.sendto(__import__('struct').pack('<Qq',0,-1),str(dh_path))
   except OSError:pass
   dh.close()
  if native is not None:
   try:
    if native.process is not None:native.process.wait(timeout=2.)
   except __import__('subprocess').TimeoutExpired:native.stop()
  if rt is not None:rt.close()
  if commands is not None:commands.close()
  if temporary is not None:temporary.cleanup()
  (run/'execution_summary.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':raise SystemExit(main())
