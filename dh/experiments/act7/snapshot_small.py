import io,json,tarfile,subprocess
from pathlib import Path
base=Path.home()/'data/jaka_trial_20261201/act7_train';run=Path((base/'latest-run.txt').read_text().strip());dataset=Path.home()/'data/jaka_dh_datasets/dh7_clean_20261203_2e50ebe0';out=base/'training_evidence_snapshot_20261203.tar.gz'
processes=subprocess.run(['pgrep','-af','^python /out/train_act7_clean58.py'],capture_output=True,text=True).stdout.strip()
unit='act7-inhibit-'+run.name+'.service';inhibit=subprocess.run(['systemctl','show',unit,'-p','ActiveState','-p','SubState','-p','ExecMainStatus'],capture_output=True,text=True).stdout.strip()
valid=[]
if (run/'metrics.jsonl').exists():
 for line in (run/'metrics.jsonl').read_text().splitlines():
  try:json.loads(line);valid.append(line)
  except ValueError:pass
info=dict(client_date='2026-12-03',training_run=str(run),training_process=processes,inhibit_service=inhibit,latest_valid_event=json.loads(valid[-1]) if valid else None,snapshot_only=True,training_modified=False,server_clock_may_differ=True)
with tarfile.open(out,'w:gz') as archive:
 for name in ('training_config.json','normalization_train_only.json','best_checkpoint.json','completed.json'):
  file=run/name
  if file.exists():archive.add(file,arcname='second-training/'+name)
 for name in ('dataset.json','splits.json','summary.json','normalization_train_only.json','normalization_provenance.json','latest8_review_snapshot_20261203.json'):
  file=dataset/name
  if file.exists():archive.add(file,arcname='dataset58/'+name)
 for name,content in [('second-training/metrics_snapshot.jsonl','\n'.join(valid)+'\n'),('snapshot_status.json',json.dumps(info,ensure_ascii=False,indent=2))]:
  data=content.encode();entry=tarfile.TarInfo(name);entry.size=len(data);archive.addfile(entry,io.BytesIO(data))
print(json.dumps(dict(package=str(out),bytes=out.stat().st_size,training_alive=bool(processes),inhibit=inhibit),ensure_ascii=False))
