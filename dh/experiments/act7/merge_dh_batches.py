"""Create a non-destructive union of the trained DH dataset and the operator's added batch."""
import json,sys,os,uuid
from pathlib import Path
from collections import Counter
import numpy as np
ROOT=Path.home()/'projects/jaka-edg8ms-capture-validated-20261126'
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tools')];os.chdir(ROOT)
from episode_dataset.dh_validation import audit_episode,leading_unavailable_sample_count
from episode_dataset.validation import validate_episode
from prepare_dh_session import check_hdf5,prepare_session
base=Path.home()/'data'
prior=base/'jaka_trial_20261201/prepared_1795805865669873334'
old=json.loads((prior/'dataset.json').read_text());splits=json.loads((prior/'splits.json').read_text())
out=base/'jaka_dh_merged'/('merge_20261203_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True)
(out/'hdf5').mkdir();(out/'reports').mkdir()
def save(name,obj):
 p=out/name;t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n');t.replace(p)
known={str(Path(e['source_episode']).resolve()) for e in old['episodes']}
new=[]
for raw in (base/'jaka_dh_episodes',ROOT/'data/dh_episodes'):
 for session in sorted(raw.glob('session_20261129_*')):
  sp=session/'session.json'
  if not sp.exists():continue
  s=json.loads(sp.read_text())
  episodes=sorted((session/'episodes').glob('episode_*'))
  if not episodes:new.append(dict(source_session=str(session),source_episode=None,source_status='no_episode',session_status=s.get('status'),robot_returncode=s.get('robot_returncode'),status='excluded',reason='no_recorded_episode'));continue
  for ep in episodes:
   key=str(ep.resolve())
   if key in known:continue
   q=json.loads((ep/'quality.json').read_text()) if (ep/'quality.json').exists() else {}
   m=json.loads((ep/'episode.json').read_text()) if (ep/'episode.json').exists() else {}
   item=dict(source_session=str(session),source_episode=key,source_status=m.get('status'),session_status=s.get('status'),robot_returncode=s.get('robot_returncode'),stop_reason=s.get('stop_reason'),samples=q.get('samples'),valid_samples=q.get('valid_samples'),status='pending',visual_review='unreviewed',operator_review=s.get('operator_review'))
   if m.get('status')!='success' or ep.suffix=='.partial':item.update(status='excluded',reason='not_success_or_partial')
   elif s.get('status')!='closed':item.update(status='excluded',reason='session_not_closed')
   new.append(item)
save('new_batch_inventory.json',new)
print('MERGE_OUTPUT='+str(out),flush=True)
print('NEW_BATCH_INVENTORY',json.dumps(dict(entries=len(new),labels=dict(Counter(x['source_status'] for x in new)))),flush=True)
existing={}
for report in (base/'jaka_dh_derived').glob('*/materialization.json'):
 try:d=json.loads(report.read_text())
 except (OSError,ValueError):continue
 for e in d.get('episodes',[]):
  if e.get('status')=='training_ready' and e.get('hdf5') and e.get('source_episode'):
   existing[str(Path(e['source_episode']).resolve())]=dict(e,report=str(report))
merged=[];excluded=[]
for entry in old['episodes']:
 e=dict(entry)
 try:
  e['check']=check_hdf5(Path(e['hdf5']),expected_rows=e['rows'])
  e['batch']='previous_54';e['split']='train' if e['source_episode'] in splits['train'] else 'validation'
  merged.append(e)
 except Exception as err:excluded.append(dict(e,status='excluded',reason='old_data_recheck_failed',error=str(err)))
for index,item in enumerate(new,1):
 if item['status']!='pending':excluded.append(item);continue
 ep=Path(item['source_episode']);session=Path(item['source_session']);s=json.loads((session/'session.json').read_text())
 try:
  trim=leading_unavailable_sample_count(ep)
  audit=audit_episode(ep,s,trim_start_samples=trim)
  save('reports/'+session.name+'-audit.json',audit)
  item['trim_prefix_samples']=trim;item['audit']=audit
  if not audit['raw_alignment_pass']:raise ValueError('raw audit failed: '+json.dumps(audit['errors']))
  prepared=existing.get(item['source_episode'])
  if prepared is None:
   review=s.get('operator_review') or {}
   reviewed=review.get('reviewed_success') is True and s.get('easy_finish_command')=='s' and review.get('episode')==ep.name
   if not reviewed:raise ValueError('no matching operator confirmation; retained for review, no relabeling')
   run,report=prepare_session(session,out/'new_derived',reviewed_success=True)
   candidates=[e for e in report['episodes'] if e.get('source_episode')==str(ep) and e.get('status')=='training_ready']
   if len(candidates)!=1:raise ValueError('materialization did not pass: '+json.dumps(report['episodes']))
   prepared=candidates[0]
  derived=Path(prepared['derived_episode']);v=validate_episode(derived,deep=True)
  if not v['valid']:raise ValueError('derived validation failed: '+json.dumps(v['errors']))
  rows=v['sample_count'];hdf=Path(prepared['hdf5']);check=check_hdf5(hdf,expected_rows=rows)
  e=dict(source_episode=str(ep),derived_episode=str(derived),hdf5=str(hdf),rows=rows,check=check,batch='added_batch_20261203',split='unassigned',visual_review='unreviewed',operator_confirmed_success=True,source_success_label=v['success_label'],status='data_ready',trim_prefix_samples=trim)
  merged.append(e);item.update(status='data_ready',rows=rows,hdf5=str(hdf))
  print('NEW_DATA_PASS',index,session.name,'rows='+str(rows),'trim='+str(trim),flush=True)
 except Exception as err:
  item.update(status='excluded',reason='technical_or_review_check_failed',error=str(err));excluded.append(item);print('NEW_DATA_HOLD',index,session.name,str(err),flush=True)
 save('new_batch_inventory.json',new)
 save('progress.json',dict(included=len(merged),excluded=len(excluded),checked_new=index))
seen=set()
for e in merged:
 key=str(Path(e['source_episode']).resolve());assert key not in seen;seen.add(key)
 name=Path(key).parents[1].name+'__'+Path(key).name+'.hdf5'
 link=out/'hdf5'/name;link.symlink_to(Path(e['hdf5']).resolve());e['merged_hdf5']=str(link)
manifest=dict(schema='jaka_dh.merged_dataset.v1',created_client_date='2026-12-03',prior_manifest=str(prior/'dataset.json'),state_dim=7,action_dim=7,episodes=merged,selection_policy='preserve_previous_selection;new_success_requires_raw_audit_and_derived_validation',raw_files_modified=False,normalization_note='Do not reuse previous training statistics for a new split without recomputing train-only statistics.',split_note='Previous 43/11 partition retained; newly added episodes unassigned, not silently added to train or validation.')
save('dataset.json',manifest);save('excluded.json',excluded)
newitems=[e for e in merged if e['batch']=='added_batch_20261203']
def stats(entries):
 secs=np.array([e['rows']/30 for e in entries]);return dict(episodes=len(entries),samples=sum(e['rows'] for e in entries),seconds_min=float(secs.min()) if len(secs) else None,seconds_max=float(secs.max()) if len(secs) else None,seconds_mean=float(secs.mean()) if len(secs) else None,seconds_median=float(np.median(secs)) if len(secs) else None,duration_semantics='retained_samples/30, not physical source elapsed time')
summary=dict(previous=stats([e for e in merged if e['batch']=='previous_54']),added=stats(newitems),total=stats(merged),new_batch_inventory_entries=len(new),new_batch_labels=dict(Counter(e['source_status'] for e in new)),held_or_excluded_new=len(new)-len(newitems),split_counts=dict(Counter(e['split'] for e in merged)),output=str(out),training_not_started=True)
save('summary.json',summary)
for kind,entries in [('all',merged),('previous_train',[e for e in merged if e['split']=='train']),('previous_validation',[e for e in merged if e['split']=='validation']),('added_unassigned',newitems)]:
 (out/(kind+'-hdf5-paths.txt')).write_text(''.join(e['merged_hdf5']+'\n' for e in entries))
print('MERGE_COMPLETE',json.dumps(summary,ensure_ascii=False),flush=True)
