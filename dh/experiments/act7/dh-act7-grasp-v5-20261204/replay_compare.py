"""Recorded-input selector comparison, not a counterfactual robot rollout."""
import json
from pathlib import Path
import numpy as np
from temporal_policy import TemporalPolicy
from dh_act_boundary import select_action, PERIOD_NS

B=Path('/home/user01/data/jaka_trial_20261201/act7_train')
out={'semantics':'causal logged-input selector replay only; different robot commands would change subsequent observations', 'runs':{}}
for name in ['mlRvZUd0','hwg42R4a','GQ07N2U9']:
    p=B/('shadow-live-'+name)
    commands=[json.loads(x) for x in (p/'commands.jsonl').read_text().splitlines()]
    predictions=[json.loads(x) for x in (p/'predictions.jsonl').read_text().splitlines()]
    by_stamp={x['input_ns']:x for x in predictions}
    selector=TemporalPolicy();modes={'latest':[],'temporal':[],'commit_1s':[]}
    contributors=[];errors=[];committed=None;committed_at=None
    trace=[]
    for cmd in commands:
        now=cmd['now_ns'];record=by_stamp[cmd['input_ns']]
        try:
            latest,_,_=select_action(record,now)
            fused,_,_,info=selector.select(record,now)
            if committed is None or now-committed_at>=1_000_000_000:
                committed=record;committed_at=now
            index=(now-committed['input_ns'])//PERIOD_NS
            committed_action=np.array(committed['action_chunk_raw'][min(59,index)],float)
            committed_action[6]=np.clip(committed_action[6],0,1)
            for key,a in [('latest',latest),('temporal',fused),('commit_1s',committed_action)]:modes[key].append(a)
            contributors.append(info['num_contributors'])
            trace.append({'now_ns':now,'live_input_ns':record['input_ns'],'latest':latest.tolist(),'temporal':fused.tolist(),'contributors':info['contributors']})
        except Exception as e:errors.append({'now_ns':now,'error':str(e)})
    report={}
    for key,values in modes.items():
        a=np.array(values);changes=np.flatnonzero((a[1:,6]>=.5)!=(a[:-1,6]>=.5))+1
        report[key]={'samples':len(a),'dh_min':float(a[:,6].min()),'dh_max':float(a[:,6].max()),
            'crossings':[{'seconds':round((trace[i]['now_ns']-trace[0]['now_ns'])/1e9,3),'opening':bool(a[i,6]>=.5)} for i in changes],
            'joint_max_adjacent_change_deg':np.rad2deg(np.max(np.abs(np.diff(a[:,:6],axis=0)),axis=0)).tolist()}
    out['runs'][name]={'comparison':report,'errors':errors,'max_contributors':max(contributors),'historical_horizon_reached':max(c['source_horizon'] for t in trace for c in t['contributors'])}
    target=Path(__file__).parent/('replay_'+name+'.jsonl')
    target.write_text('\n'.join(json.dumps(x) for x in trace)+'\n')
target=Path(__file__).parent/'replay_comparison.json';target.write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
