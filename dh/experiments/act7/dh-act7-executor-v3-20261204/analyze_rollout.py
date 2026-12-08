import json,sys
from pathlib import Path
import numpy as np,cv2,h5py
p=Path(sys.argv[1]) if len(sys.argv)>1 else Path.home()/'data/jaka_trial_20261201/act7_train/shadow-live-LKPCsm7X';out=p/'analysis';out.mkdir(exist_ok=True)
rows=[json.loads(s) for s in (p/'commands.jsonl').read_text().splitlines()]
t=np.array([r['now_ns'] for r in rows]);t=(t-t[0])/1e9
q=np.array([r['measured'] for r in rows]);a=np.array([r['action'] for r in rows]);metrics={}
for start,end in ((0,10),(10,20),(20,31)):
 m=(t>=start)&(t<end);metrics[str(start)+'-'+str(end)]={'measured_joint_range_deg':np.rad2deg(np.ptp(q[m],axis=0)).round(3).tolist(),'target_joint_range_deg':np.rad2deg(np.ptp(a[m,:6],axis=0)).round(3).tolist(),'gripper_target_range':(float(a[m,6].min()),float(a[m,6].max())),'target_minus_measured_mae_deg':np.rad2deg(np.abs(a[m,:6]-q[m]).mean(axis=0)).round(3).tolist()}
for f in p.glob('capture/session_*/control/*.native_metrics.json'):
 n=json.loads(f.read_text());metrics['native']={k:n.get(k) for k in ('outcome','error_code','hard_timing_misses','controller_error_code','maximum_tracking_difference_rad_per_joint')}
def sheet(frames,path):
 tiles=[]
 for title,bgr in frames:
  tile=cv2.resize(bgr,(480,360));cv2.putText(tile,title,(10,25),cv2.FONT_HERSHEY_SIMPLEX,.65,(0,255,255),2);tiles.append(tile)
 cols=4 if len(tiles)==12 else 3
 cv2.imwrite(str(path),np.vstack([np.hstack(tiles[i:i+cols]) for i in range(0,len(tiles),cols)]))
ep=next(p.glob('capture/session_*/episodes/episode_000001'))
for role in ('workspace','wrist'):
 cap=cv2.VideoCapture(str(ep/role/'rgb.mp4'));n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));fps=cap.get(cv2.CAP_PROP_FPS);frames=[]
 for frac in np.linspace(0,1,12):
  index=min(n-1,int(frac*(n-1)));cap.set(cv2.CAP_PROP_POS_FRAMES,index);ok,im=cap.read()
  if not ok:raise RuntimeError('cannot decode '+role)
  frames.append((role+' t=%.1fs'%(index/fps),im))
 cap.release();sheet(frames,out/(role+'.jpg'))
manifest=json.loads((Path.home()/'data/jaka_trial_20261201/prepared_1795805865669873334/dataset.json').read_text());e=next(x for x in manifest['episodes'] if '201423_30248' in x['source_episode'])
with h5py.File(e['hdf5'],'r') as f:
 for role in ('workspace','wrist'):
  d=f['observations/images/'+role];frames=[('training '+role+' %d'%i,cv2.cvtColor(d[i],cv2.COLOR_RGB2BGR)) for i in np.linspace(0,len(d)-1,6,dtype=int)];sheet(frames,out/('training_'+role+'.jpg'))
(out/'metrics.json').write_text(json.dumps(metrics,indent=2));print(json.dumps(metrics));print('ANALYSIS',out)
