"""Prepare a separate precision fine-tuning candidate; never starts training."""
import ast
from pathlib import Path

HERE=Path(__file__).resolve().parent
source=(HERE/'train_source.py').read_text()
def replace(before,after):
 global source
 assert source.count(before)==1,before
 source=source.replace(before,after)
replace('from torch.utils.data import Dataset,DataLoader','from torch.utils.data import Dataset,DataLoader,WeightedRandomSampler\nfrom phase_metrics import PhaseMetrics')
replace("CAMERAS=('workspace','wrist')", "CAMERAS=('workspace','wrist')\nINIT=Path(os.environ['JAKA_INIT_POLICY'])")
replace("stats=json.loads((ROOT/'normalization_train_only.json').read_text());lookup=", "stats=json.loads((ROOT/'normalization_train_only.json').read_text());assert stats==json.loads((INIT.parents[1]/'normalization_train_only.json').read_text()),'initial checkpoint normalization differs from dataset';lookup=")
replace("default=100000", "default=10000")
replace("optimizer_lr=1e-5,optimizer_lr_backbone=1e-5", "optimizer_lr=2e-6,optimizer_lr_backbone=1e-6")
replace("policy=ACTPolicy(cfg).to(device);optimizer=torch.optim.AdamW(policy.get_optim_params(),lr=1e-5,weight_decay=1e-4)",
        "policy=ACTPolicy.from_pretrained(INIT).to(device);policy.config.optimizer_lr=2e-6;policy.config.optimizer_lr_backbone=1e-6;optimizer=torch.optim.AdamW(policy.get_optim_params(),lr=2e-6,weight_decay=1e-4)")
replace("loader=getloader(train,True,4);vloader=getloader(val,False,2)",'''weights=[];sampling_report=[]
 for item in trainitems:
  with h5py.File(item['hdf5'],'r') as f:targets=np.asarray(f['action'][:,6])
  w=np.ones(len(targets),dtype=np.float64)
  close=np.flatnonzero((targets[1:]<.5)&(targets[:-1]>=.5))+1
  release=np.flatnonzero((targets[1:]>=.5)&(targets[:-1]<.5))+1
  if len(close):
   i=int(close[0]);w[max(0,i-60):min(len(w),i+16)]=3.
   later=release[release>i]
   if len(later):
    j=int(later[0]);w[max(0,j-30):min(len(w),j+31)]=np.maximum(w[max(0,j-30):min(len(w),j+31)],2.)
  weights.extend(w.tolist());sampling_report.append({'episode':item['source_episode'],'frames':len(w),'grasp_weight3_frames':int((w==3).sum()),'release_weight2_frames':int((w==2).sum())})
 assert len(weights)==len(train)
 sampler=WeightedRandomSampler(torch.tensor(weights,dtype=torch.double),len(train),replacement=True,generator=torch.Generator().manual_seed(20261204))
 loader=DataLoader(train,batch_size=args.batch_size,sampler=sampler,num_workers=4,pin_memory=True,persistent_workers=True,worker_init_fn=workers_init,multiprocessing_context='spawn')
 vloader=getloader(val,False,2)
 (out/'sampling_report.json').write_text(json.dumps(sampling_report,indent=2))''')
replace("'learning_rate':1e-5,'backbone_learning_rate':1e-5", "'learning_rate':2e-6,'backbone_learning_rate':1e-6")
replace("'method':'official_LeRobot_ACT'", "'method':'official_LeRobot_ACT_precision_candidate','initial_policy':str(INIT),'sampling':'train only: grasp3x release2x rest1x; unchanged validation','camera_preprocessing':'unchanged RGB/ImageNet; no deployment crop' ")
replace("if step==1000 or step%10000==0 or step==args.steps:", "if step%1000==0 or step==args.steps:")
replace("score=evaluate(step,limit=512 if step==1000 and step<args.steps else None)", "score=evaluate(step,limit=None)")
replace("try:\n  for step in range(1,args.steps+1):", "baseline=evaluate(0);best=baseline;(out/'best_checkpoint.json').write_text(json.dumps({'step':0,'normalized_l1':baseline,'path':str(INIT),'is_initial_policy':True},indent=2))\n try:\n  for step in range(1,args.steps+1):")
start=source.index(' @torch.no_grad()\n def evaluate(')
end=source.index(' def checkpoint(',start)
source=source[:start]+''' @torch.no_grad()
 def evaluate(step,limit=None):
  policy.eval();abs_sum=torch.zeros(7,device=device);valid_count=0;norm_sum=0.;seen=0;phase=PhaseMetrics(valitems)
  print('VALIDATION_START',step,'frames',len(val),flush=True)
  for b in vloader:
   b=todevice(b);pred=policy.predict_action_chunk(b);valid=~b['action_is_pad'];error=(pred-b['action']).abs();mask=valid.unsqueeze(-1)
   assert torch.isfinite(pred).all(),'nonfinite validation prediction'
   abs_sum+=(error*ast*mask).sum((0,1));valid_count+=int(valid.sum());norm_sum+=float((error*mask).sum())
   phase.update(seen,(error[:,0,:]*ast).cpu().numpy());seen+=len(pred)
   if seen%1024==0:print('VALIDATION_PROGRESS',step,seen,'/',len(val),flush=True)
   if limit and seen>=limit:break
  mae=(abs_sum/max(valid_count,1)).cpu().tolist()
  record={'event':'validation','step':step,'evaluated_start_frames':seen,'normalized_l1':norm_sum/max(valid_count*7,1),'per_joint_mae_rad':mae[:6],'gripper_mae_normalized':mae[6],'phase_first_action':phase.report()}
  log(record);return record['normalized_l1']
'''+source[end:]
replace("'config':config}","'config':{k:config[k] for k in ('method','training_steps','batch_size','learning_rate','backbone_learning_rate','initial_policy','sampling','train_episodes','validation_episodes','input_state_dim','output_action_dim')}}")
ast.parse(source)
(HERE/'train_precision_candidate.py').write_text(source)
print('PRECISION_CANDIDATE_PREPARED_NO_TRAINING_STARTED')
