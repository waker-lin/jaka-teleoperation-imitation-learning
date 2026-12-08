"""CPU-only causal selector ablation. No SDK, model loading, or robot commands."""
import os,sys,json,time
from pathlib import Path
import numpy as np,mujoco

B=Path('/home/user01/data/jaka_trial_20261201/act7_train')
ROOT=Path('/home/user01/projects/jaka-edg8ms-capture-validated-20261126')
HERE=Path(__file__).resolve().parent
allowed=set(os.sched_getaffinity(0))-{6}
if allowed:os.sched_setaffinity(0,{min(allowed)})
sys.path[:0]=[str(B/'dh-act7-temporal-v4-20261204'),str(ROOT/'src')];os.chdir(ROOT)
from temporal_policy import TemporalPolicy
from act_temporal_executor import AbsoluteTimeTemporalEnsembler
from dh_act_boundary import PERIOD_NS
from quest_jaka_sim.simulation import ReplayConfig,SharedJakaTargetGenerator

configs=[{'horizon':h,'coefficient':c,'id':f'h{h}_c{c:g}'} for h in [9,17,29,59] for c in [-.2,0.,.01,.1]]
def selector(config):
 p=TemporalPolicy();p.ensemble=AbsoluteTimeTemporalEnsembler(action_dim=7,chunk_size=60,
   coefficient=config['coefficient'],max_source_horizon=config['horizon'],
   max_prediction_age_ticks=config['horizon'],capacity=4096)
 return p

input_root=B/'tcp-eval-20261204-NMV1HR4K'
metadata=json.loads((input_root/'metadata.json').read_text());data=np.load(input_root/'original50k.npz')
pred=data['prediction'];target=data['target'];samples=metadata['samples']
assert pred.shape==(760,60,7)
g=SharedJakaTargetGenerator(ReplayConfig.load('configs/sim/quest_xrobo_dh8.yaml'))
def fk(q):
 g.ik.data.qpos[g.arm_qpos_ids]=q;mujoco.mj_forward(g.model,g.ik.data)
 return g.ik.data.xpos[g.palm_body_id].copy()*1000,g.ik.data.xmat[g.palm_body_id].reshape(3,3).copy()
def angle(a,b):return float(np.degrees(np.arccos(np.clip((np.trace(a.T@b)-1)/2,-1,1))))
truth=[fk(q[:6]) for q in target[:,0]]
episodes={}
for i,s in enumerate(samples):episodes.setdefault(s['episode'],[]).append(i)
assert len(episodes)==10

run_names=['mlRvZUd0','GQ07N2U9','GlVC1vnZ','5nM7KF0C']
logs={}
for name in run_names:
 p=B/('shadow-live-'+name)
 cmds=[json.loads(x) for x in (p/'commands.jsonl').read_text().splitlines()]
 predictions={r['input_ns']:r for r in [json.loads(x) for x in (p/'predictions.jsonl').read_text().splitlines()]}
 logs[name]=(cmds,predictions)

report={'semantics':{'validation':'original50k; same recorded teacher-forced inputs, 10 validation episodes; not closed-loop accuracy',
 'simulation':'query rate10Hz, command30Hz; latency1/2/3 ticks and query-phase0/1/2 sensitivity',
 'history':'older aligned forecasts, never substitute for live <=250ms freshness',
 'real_log_replay':'uses only predictions actually consumed in old run; changed commands would change future observations'},
 'configs':[]}

for config in configs:
 started=time.monotonic();errors=[];angles=[];per_episode={};gripper_errors=[];close_delays=[];missing_close=0;maxjump=0.
 for episode,indices in episodes.items():
  local=[];relative=np.array([samples[i]['index']-samples[i]['close_index'] for i in indices]);close=int(np.flatnonzero(relative==0)[0])
  for latency in [1,2,3]:
   for phase in [0,1,2]:
    p=selector(config);previous=None;first_close=None
    for tick,index in enumerate(indices):
     query=tick-latency
     query=query-((query-phase)%3)
     if query<phase:continue
     qi=indices[query];stamp=10_000_000_000+query*PERIOD_NS;now=10_000_000_000+tick*PERIOD_NS
     record={'input_ns':stamp,'command_authority':False,'action_chunk_raw':pred[qi].tolist()}
     a,_,_,_=p.select(record,now)
     if previous is not None:maxjump=max(maxjump,float(np.max(np.abs(np.degrees(a[:6]-previous)))))
     previous=a[:6]
     if first_close is None and a[6]<.5:first_close=tick
     if -15<=relative[tick]<=15:
      pos,rot=fk(a[:6]);tp,tr=truth[index];e=float(np.linalg.norm(pos-tp))
      errors.append(e);local.append(e);angles.append(angle(rot,tr));gripper_errors.append(abs(float(a[6])-target[index,0,6]))
    if first_close is None:missing_close+=1
    else:close_delays.append((first_close-close)/30.)
  per_episode[episode]=float(np.mean(local))
 result={'config':config,'validation':{'samples':len(errors),'episode_position_mean_mm':per_episode,
  'position_mean_mm':float(np.mean(errors)),'position_p95_mm':float(np.percentile(errors,95)),
  'orientation_mean_deg':float(np.mean(angles)),'gripper_mae':float(np.mean(gripper_errors)),
  'first_close_delay_median_s':float(np.median(close_delays)) if close_delays else None,
  'missing_close_scenarios':missing_close,'joint_max_adjacent_change_deg':maxjump},'replays':{}}
 for name,(cmds,predictions) in logs.items():
  p=selector(config);old=None;transitions=[];jumps=[];actions=[];faults=[]
  saw_closed=False;open_start=None;max_open_dwell=0;last_now=None
  for cmd in cmds:
   try:
    a,_,_,_=p.select(predictions[cmd['input_ns']],cmd['now_ns'])
    binary=1000 if a[6]>=.5 else 0
    last_now=cmd['now_ns']
    if binary==0:
     saw_closed=True
     if open_start is not None:max_open_dwell=max(max_open_dwell,last_now-open_start);open_start=None
    elif saw_closed and open_start is None:open_start=last_now
    if old is not None:
     jumps.append(float(np.max(np.abs(np.degrees(a[:6]-old[:6])))))
     if (a[6]>=.5)!=(old[6]>=.5):transitions.append({'seconds':round((cmd['now_ns']-cmds[0]['now_ns'])/1e9,3),'opening':binary==1000})
    actions.append(a);old=a
   except Exception as e:faults.append({'time':cmd['now_ns'],'error':str(e)})
  if open_start is not None:max_open_dwell=max(max_open_dwell,last_now+PERIOD_NS-open_start)
  result['replays'][name]={'transitions':transitions,'transition_count':len(transitions),
   'opens_after_first_close':any(x['opening'] for x in transitions),
   'maximum_open_after_close_dwell_s':max_open_dwell/1e9,
   'opens_sustained_500ms_after_close':max_open_dwell>=500_000_000,
   'joint_max_adjacent_change_deg':max(jumps) if jumps else None,'faults':faults,'samples':len(actions)}
 report['configs'].append(result)
 (HERE/'results.json').write_text(json.dumps(report,indent=2))
 print('SWEEP',config['id'],'mean_mm',round(result['validation']['position_mean_mm'],3),
  'p95_mm',round(result['validation']['position_p95_mm'],3),
  'sustained_open_replays',[result['replays'][n]['opens_sustained_500ms_after_close'] for n in run_names],
  'seconds',round(time.monotonic()-started,1),flush=True)

baseline=next(x for x in report['configs'] if x['config']['horizon']==59 and x['config']['coefficient']==.01)
for result in report['configs']:
 delta=np.array([result['validation']['episode_position_mean_mm'][e]-baseline['validation']['episode_position_mean_mm'][e] for e in sorted(episodes)])
 rng=np.random.default_rng(20261204);boot=rng.choice(delta,(10000,len(delta)),replace=True).mean(1)
 result['paired_vs_v4']={'mean_episode_delta_mm':float(delta.mean()),'episodes_improved':int((delta<0).sum()),
   'descriptive_bootstrap95_mm':np.percentile(boot,[2.5,97.5]).tolist()}
(HERE/'results.json').write_text(json.dumps(report,indent=2));print('EXECUTION_SWEEP_RESULT='+str(HERE/'results.json'))
