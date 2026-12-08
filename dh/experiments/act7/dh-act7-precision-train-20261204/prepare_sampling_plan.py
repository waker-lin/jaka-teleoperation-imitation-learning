"""Audit candidate sampling on existing training split; no torch, no training."""
import json
from pathlib import Path
import h5py
import numpy as np

D=Path('/home/user01/data/jaka_dh_datasets/dh7_clean_20261203_2e50ebe0')
m=json.loads((D/'dataset.json').read_text());split=json.loads((D/'splits.json').read_text())
assert not set(split['train'])&set(split['validation'])
report=[]
for e in m['episodes']:
 if e['source_episode'] not in split['train']:continue
 with h5py.File(e['hdf5'],'r') as f:a=f['action'][:,6]
 w=np.ones(len(a));close=np.flatnonzero((a[1:]<.5)&(a[:-1]>=.5))+1
 release=np.flatnonzero((a[1:]>=.5)&(a[:-1]<.5))+1
 if len(close):
  i=int(close[0]);w[max(0,i-60):min(len(w),i+16)]=3
  later=release[release>i]
  if len(later):
   j=int(later[0]);w[max(0,j-30):min(len(w),j+31)]=np.maximum(w[max(0,j-30):min(len(w),j+31)],2)
 assert len(w)==e['rows'] and np.isfinite(w).all() and (w>0).all()
 report.append({'source':e['source_episode'],'frames':len(w),'grasp3x':int((w==3).sum()),'release2x':int((w==2).sum()),'rest1x':int((w==1).sum())})
assert len(report)==48
out={'training_episodes':len(report),'validation_episodes_unchanged':len(split['validation']),
 'training_frames':sum(x['frames'] for x in report),'grasp_frames':sum(x['grasp3x'] for x in report),
 'release_frames':sum(x['release2x'] for x in report),'rest_frames':sum(x['rest1x'] for x in report),'episodes':report}
(Path(__file__).parent/'sampling_plan.json').write_text(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items() if k!='episodes'},indent=2))
print('SAMPLING_PLAN_PREPARED_NO_TRAINING_STARTED')
