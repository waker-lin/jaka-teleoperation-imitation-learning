"""Export paired grasp predictions; container has no robot network access."""
import json,hashlib
from pathlib import Path
import h5py,numpy as np,torch
from torch.utils.data import Dataset,DataLoader
from lerobot.policies.act.modeling_act import ACTPolicy

B=Path('/out');D=Path('/home/user01/data/jaka_dh_datasets/dh7_clean_20261203_2e50ebe0')
models=[('original50k',B/'clean58_run_20261130_042515_28143/step_050000/policy',B/'clean58_run_20261130_042515_28143/normalization_train_only.json'),
        ('candidate1000',B/'precision-candidate-20261204-lCpvnJs5/run/step_001000/policy',B/'precision-candidate-20261204-lCpvnJs5/run/normalization_train_only.json')]
manifest=json.loads((D/'dataset.json').read_text());items=[e for e in manifest['episodes'] if e['split']=='validation']
samples=[]
for e in items:
 with h5py.File(e['hdf5'],'r') as f:
  target=f['action'][:,6];close=np.flatnonzero((target[1:]<.5)&(target[:-1]>=.5))+1
  assert len(close),e['source_episode']
  c=int(close[0])
  for i in range(max(0,c-60),min(e['rows'],c+16)):
   samples.append({'hdf5':e['hdf5'],'episode':e['source_episode'],'index':i,'close_index':c,'rows':e['rows']})
assert len(items)==10 and len(samples)==760
torch.set_num_threads(2);torch.manual_seed(20261204)

class GraspSamples(Dataset):
 def __init__(self,stats):
  self.sm=np.asarray(stats['state']['mean'],np.float32);self.ss=np.maximum(stats['state']['std'],.01).astype(np.float32)
  self.handle=None;self.path=None
 def __len__(self):return len(samples)
 def __getitem__(self,n):
  s=samples[n];i=s['index']
  if self.path!=s['hdf5']:
   if self.handle is not None:self.handle.close()
   self.handle=h5py.File(s['hdf5'],'r');self.path=s['hdf5']
  f=self.handle;q=np.asarray(f['observations/qpos'][i],np.float32);a=f['action'][i:min(i+60,s['rows'])];valid=len(a)
  a=np.pad(a,((0,60-valid),(0,0)),mode='edge')
  out={'observation.state':((q-self.sm)/self.ss).astype(np.float32),'target':a,'state_raw':q,'valid':np.arange(60)<valid}
  for role in ('workspace','wrist'):out['observation.images.'+role]=f['observations/images/'+role][i].transpose(2,0,1).copy()
  return out
 def close(self):
  if self.handle is not None:self.handle.close()

normalizations=[json.loads(p.read_text()) for _,_,p in models];assert normalizations[0]==normalizations[1]
metadata={'semantics':'teacher-forced prediction vs accepted demonstration action, not object alignment or robot absolute accuracy',
 'sample_count':len(samples),'episodes':len(items),'horizons':[0,3,15,59],
 'manifest_sha256':hashlib.sha256((D/'dataset.json').read_bytes()).hexdigest(),'samples':samples,'models':{}}
for (label,checkpoint,norm),stats in zip(models,normalizations):
 policy=ACTPolicy.from_pretrained(checkpoint).cuda().eval();data=GraspSamples(stats);loader=DataLoader(data,batch_size=16,shuffle=False,num_workers=0)
 mean=torch.tensor([.485,.456,.406],device='cuda').view(1,3,1,1);std=torch.tensor([.229,.224,.225],device='cuda').view(1,3,1,1)
 am=np.asarray(stats['action']['mean']);asc=np.maximum(stats['action']['std'],.01)
 predictions=[];targets=[];states=[];masks=[]
 for index,b in enumerate(loader):
  inp={'observation.state':b['observation.state'].cuda()}
  for role in ('workspace','wrist'):
   key='observation.images.'+role;inp[key]=(b[key].cuda().float()/255-mean)/std
  with torch.inference_mode():a=policy.predict_action_chunk(inp).cpu().numpy()*asc+am
  assert a.shape[1:]==(60,7) and np.isfinite(a).all()
  predictions.append(a);targets.append(b['target'].numpy());states.append(b['state_raw'].numpy());masks.append(b['valid'].numpy())
  if index%10==0:print('GRASP_PREDICT',label,min((index+1)*16,len(data)),'/',len(data),flush=True)
 np.savez(Path('/work')/(label+'.npz'),prediction=np.concatenate(predictions),target=np.concatenate(targets),state=np.concatenate(states),valid=np.concatenate(masks))
 metadata['models'][label]={'checkpoint':str(checkpoint),'normalization':str(norm)}
 data.close();del policy;torch.cuda.empty_cache()
Path('/work/metadata.json').write_text(json.dumps(metadata,indent=2))
print('PAIRED_GRASP_PREDICTIONS=PASS')
