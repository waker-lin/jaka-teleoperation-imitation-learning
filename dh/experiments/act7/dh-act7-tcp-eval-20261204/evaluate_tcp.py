"""Offline FK only; no SDK imports, no network, never mj_step."""
import argparse,os,sys,json,hashlib
from pathlib import Path
import numpy as np,mujoco

def errors(p,r,pt,rt):
 delta=p-pt
 angle=np.degrees(np.arccos(np.clip((np.trace(np.swapaxes(rt,-1,-2)@r,axis1=-2,axis2=-1)-1)/2,-1,1)))
 return delta,np.linalg.norm(delta,axis=-1),angle

def describe(delta,distance,angle):
 return {'samples':len(distance),'position_mean_mm':float(distance.mean()),'position_median_mm':float(np.median(distance)),
  'position_p95_mm':float(np.percentile(distance,95)),'signed_xyz_mean_mm':delta.mean(0).tolist(),
  'absolute_xyz_mean_mm':np.abs(delta).mean(0).tolist(),'orientation_mean_deg':float(angle.mean()),
  'orientation_p95_deg':float(np.percentile(angle,95))}

def self_test():
 p=np.array([[3.,4.,0.]]);r=np.array([[[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]]]);rt=np.eye(3)[None]
 _,d,a=errors(p,r,np.zeros((1,3)),rt)
 assert np.allclose(d,[5]) and np.allclose(a,[90])
 assert np.allclose(errors(p,r,p,r)[1:],([0],[0]))
 print('TCP_METRIC_GEOMETRY=PASS')

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path);ap.add_argument('--self-test',action='store_true');args=ap.parse_args()
 self_test()
 if args.self_test:return
 root=args.input.resolve();assert root.is_dir()
 R=Path('/home/user01/projects/jaka-edg8ms-capture-validated-20261126');os.chdir(R);sys.path.insert(0,str(R/'src'))
 from quest_jaka_sim.simulation import ReplayConfig,SharedJakaTargetGenerator
 cfgpath=R/'configs/sim/quest_xrobo_dh8.yaml';g=SharedJakaTargetGenerator(ReplayConfig.load(cfgpath))
 def fk(q):
  positions=[];rotations=[]
  for row in q:
   g.ik.data.qpos[g.arm_qpos_ids]=row;mujoco.mj_forward(g.model,g.ik.data)
   positions.append(g.ik.data.xpos[g.palm_body_id].copy()*1000)
   rotations.append(g.ik.data.xmat[g.palm_body_id].reshape(3,3).copy())
  return np.asarray(positions),np.asarray(rotations)
 m=json.loads((root/'metadata.json').read_text());rows=m['samples'];episodes=np.array([x['episode'] for x in rows]);indices=np.array([x['index']-x['close_index'] for x in rows])
 groups={'all_grasp':np.ones(len(rows),bool),'approach_before_close':indices<0,'exact_close':indices==0,'close_and_following':indices>=0}
 baseline=np.load(root/'original50k.npz');candidate=np.load(root/'candidate1000.npz')
 assert np.array_equal(baseline['target'],candidate['target']) and np.array_equal(baseline['state'],candidate['state']) and np.array_equal(baseline['valid'],candidate['valid'])
 report={'semantics':m['semantics'],'tcp_body':mujoco.mj_id2name(g.model,mujoco.mjtObj.mjOBJ_BODY,g.palm_body_id),
 'config_sha256':hashlib.sha256(cfgpath.read_bytes()).hexdigest(),'models':m['models'],'metrics':{},'paired_episode_comparison':{}}
 hold=fk(baseline['state'][:,:6]);saved={}
 for horizon in m['horizons']:
  valid=baseline['valid'][:,horizon].astype(bool);truth=fk(baseline['target'][:,horizon,:6]);hkey=str(horizon);report['metrics'][hkey]={}
  for label,predicted in [('original50k',baseline['prediction'][:,horizon,:6]),('candidate1000',candidate['prediction'][:,horizon,:6]),('hold_current_state',None)]:
   p,r=hold if predicted is None else fk(predicted);delta,distance,angle=errors(p,r,*truth);saved[(label,horizon)]=(distance,angle)
   report['metrics'][hkey][label]={name:describe(delta[mask&valid],distance[mask&valid],angle[mask&valid]) for name,mask in groups.items()}
  pairs=[]
  for episode in sorted(set(episodes)):
   mask=(episodes==episode)&valid
   a=saved[('original50k',horizon)][0][mask];b=saved[('candidate1000',horizon)][0][mask]
   pairs.append({'episode':episode,'baseline_mm':float(a.mean()),'candidate_mm':float(b.mean()),'delta_mm':float((b-a).mean())})
  delta=np.array([x['delta_mm'] for x in pairs]);rng=np.random.default_rng(20261204)
  bootstrap=rng.choice(delta,(10000,len(delta)),replace=True).mean(1)
  report['paired_episode_comparison'][hkey]={'episodes':len(pairs),'episodes_improved':int((delta<0).sum()),
   'mean_episode_delta_mm':float(delta.mean()),'descriptive_bootstrap95_mm':np.percentile(bootstrap,[2.5,97.5]).tolist(),'details':pairs}
 (root/'tcp_results.json').write_text(json.dumps(report,indent=2))
 for h in ['0','3']:
  print('HORIZON',h)
  for label in ['original50k','candidate1000','hold_current_state']:
   print(label,json.dumps(report['metrics'][h][label]['all_grasp']))
 print('TCP_COMPARISON_RESULT='+str(root/'tcp_results.json'))

if __name__=='__main__':main()
