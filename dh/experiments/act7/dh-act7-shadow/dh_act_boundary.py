"""DH ACT command boundary; no SDK login and no hardware on import."""
import struct
import math
import numpy as np
LOW=np.array([-6.28,-2.09,-2.27,-6.28,-2.09,-6.28])
HIGH=np.array([6.28,2.09,2.27,6.28,2.09,6.28])
MAX_POLICY_AGE_NS=250_000_000
PERIOD_NS=33_333_333

def validate_trial_duration(value):
 seconds=float(value)
 if not math.isfinite(seconds) or not 0<seconds<=60:raise ValueError('model trial duration must be finite, >0 and <=60 seconds')
 return seconds

def seed_measured_startup(adapter,joints):
 q=np.asarray(joints,dtype=float)
 if q.shape!=(6,) or not np.isfinite(q).all():raise ValueError('invalid startup measured joints')
 if not adapter.apply_joint_position(q):raise RuntimeError('startup hold publication failed')
 return adapter.last_sequence

def select_action(record,now_ns):
 if record.get('command_authority') is not False:raise ValueError('prediction provenance must be command-disabled')
 stamp=record['input_ns'];age=now_ns-stamp
 if type(stamp) is not int or not 0<=age<=MAX_POLICY_AGE_NS:raise ValueError('policy observation expired or future: age_ms=%.3f limit_ms=250'%(age/1e6))
 chunk=np.asarray(record['action_chunk_raw'],dtype=np.float64)
 if chunk.shape!=(60,7) or not np.isfinite(chunk).all():raise ValueError('policy chunk must be finite [60,7]')
 i=age//PERIOD_NS;a=chunk[i].copy()
 if np.any(a[:6]<LOW) or np.any(a[:6]>HIGH):raise ValueError('joint manufacturer envelope exceeded')
 raw=float(a[6]);a[6]=np.clip(raw,0.,1.)
 if abs(raw-a[6])>.02+1e-12:raise ValueError('DH target exceeds bounded projection tolerance')
 return a,int(i),raw

def send_action(adapter,dh_socket,dh_path,action,*,observation_ns,now_ns):
 if not adapter.apply_joint_position(action[:6],source_capture_ns=observation_ns,local_receive_ns=now_ns,processing_ns=now_ns):raise RuntimeError('JAKA publication failed')
 # Existing native single-session DH channel: normalized 0=close,1=open.
 target=1000 if float(action[6])>=0.5 else 0
 dh_socket.sendto(struct.pack('<Qq',observation_ns+MAX_POLICY_AGE_NS,target),str(dh_path))
 return target
