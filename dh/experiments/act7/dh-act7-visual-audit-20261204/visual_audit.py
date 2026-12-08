"""Paired camera ablations, fixed state, no command output or robot connection."""
import json
from pathlib import Path
import h5py
import numpy as np
import torch
from lerobot.policies.act.modeling_act import ACTPolicy

BASE=Path('/out');DATA=Path('/home/user01/data/jaka_dh_datasets/dh7_clean_20261203_2e50ebe0')
torch.set_num_threads(2);torch.manual_seed(20261204)
items=[e for e in json.loads((DATA/'dataset.json').read_text())['episodes'] if e['split']=='validation']
assert len(items)==10
samples=[]
for e in items:
 with h5py.File(e['hdf5'],'r') as f:
  a=np.asarray(f['action']);closing=np.flatnonzero((a[1:,6]<.5)&(a[:-1,6]>=.5))+1
  if not len(closing):continue
  for i in sorted({max(0,int(closing[0])+d) for d in (-45,-15,0)}):
   samples.append({'episode':e['source_episode'],'index':i,'state':f['observations/qpos'][i],
    'workspace':f['observations/images/workspace'][i],'wrist':f['observations/images/wrist'][i],
    'target':a[i:min(i+60,len(a))]})
assert len(samples)>=20
mean_rgb=np.array([123,116,103],dtype=np.uint8)
result={'semantics':{'scope':'fixed state and target; paired validation samples; not task success',
 'real_image_shuffle':'counterfactual inconsistent views measure sensitivity, not localization correctness',
 'regional_mask':'out-of-distribution diagnostic only, not proof of object attention'},
 'sample_count':len(samples),'models':{},'samples':[{'episode':s['episode'],'index':s['index']} for s in samples]}

for label,run,step in [('first60k','run_20261128_042324_17099',60000),('second50k','clean58_run_20261130_042515_28143',50000)]:
 root=BASE/run;stats=json.loads((root/'normalization_train_only.json').read_text())
 sm=np.array(stats['state']['mean'],np.float32);ss=np.maximum(stats['state']['std'],.01).astype(np.float32)
 am=np.asarray(stats['action']['mean']);ast=np.maximum(stats['action']['std'],.01)
 policy=ACTPolicy.from_pretrained(root/f'step_{step:06d}/policy').cuda().eval()
 mean=torch.tensor([.485,.456,.406],device='cuda').view(1,3,1,1);std=torch.tensor([.229,.224,.225],device='cuda').view(1,3,1,1)
 def infer(s,workspace,wrist):
  b={'observation.state':torch.from_numpy(((s['state']-sm)/ss).astype(np.float32)).unsqueeze(0).cuda()}
  for role,rgb in [('workspace',workspace),('wrist',wrist)]:
   x=torch.from_numpy(np.ascontiguousarray(rgb.transpose(2,0,1))).unsqueeze(0).cuda().float()/255
   b['observation.images.'+role]=(x-mean)/std
  with torch.inference_mode():p=policy.predict_action_chunk(b)[0].cpu().numpy()*ast+am
  assert p.shape==(60,7) and np.isfinite(p).all()
  return p
 detail=[];acc={}
 for index,s in enumerate(samples):
  # Offset by three: a different episode, preserving the same pre-close phase.
  other=samples[(index+3)%len(samples)];assert other['episode']!=s['episode']
  top=s['wrist'].copy();top[:240]=mean_rgb
  bottom=s['wrist'].copy();bottom[240:]=mean_rgb
  variants={'intact':(s['workspace'],s['wrist']),
   'repeat_intact':(s['workspace'],s['wrist']),
   'wrist_real_shuffle':(s['workspace'],other['wrist']),
   'workspace_real_shuffle':(other['workspace'],s['wrist']),
   'both_real_shuffle':(other['workspace'],other['wrist']),
   'wrist_top_masked_OOD':(s['workspace'],top),'wrist_bottom_masked_OOD':(s['workspace'],bottom)}
  baseline=None;row={'episode':s['episode'],'index':s['index'],'variants':{}}
  for mode,(w,r) in variants.items():
   p=infer(s,w,r)
   if mode=='intact':baseline=p
   n=len(s['target']);err=np.abs(p[:n]-s['target']);change=np.abs(p-baseline)
   v={'first_joint_mae_deg':float(np.rad2deg(err[0,:6]).mean()),
      'first_gripper_mae':float(err[0,6]),'chunk_joint_mae_deg':float(np.rad2deg(err[:,:6]).mean()),
      'chunk_gripper_mae':float(err[:,6].mean()),
      'first_action_change_deg':float(np.rad2deg(change[0,:6]).mean()),
      'first_gripper_change':float(change[0,6]),
      'chunk_action_change_deg':float(np.rad2deg(change[:,:6]).mean()),
      'chunk_gripper_change':float(change[:,6].mean())}
   row['variants'][mode]=v;acc.setdefault(mode,[]).append(v)
  detail.append(row)
  print('VISUAL_AUDIT',label,index+1,'/',len(samples),flush=True)
 means={mode:{key:float(np.mean([v[key] for v in values])) for key in values[0]} for mode,values in acc.items()}
 assert means['repeat_intact']['chunk_action_change_deg']<1e-4,'nondeterministic eval; inspect before interpreting camera ablations'
 result['models'][label]={'checkpoint':str(root/f'step_{step:06d}/policy'),'normalization':str(root/'normalization_train_only.json'),'means':means,'paired_details':detail}
 Path('/work/results.json').write_text(json.dumps(result,indent=2))
 del policy;torch.cuda.empty_cache()
print('CAMERA_ABLATION_COMPLETE /work/results.json')
