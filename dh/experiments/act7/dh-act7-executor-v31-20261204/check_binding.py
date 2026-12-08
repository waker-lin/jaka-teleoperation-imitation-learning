import json,ast
from pathlib import Path
base=Path.home()/'data/jaka_trial_20261201/act7_train';run=base/'clean58_run_20261130_042515_28143';best=json.loads((run/'best_checkpoint.json').read_text());assert best['step']==50000
p=run/'step_050000/policy';assert (p/'model.safetensors').stat().st_size>100_000_000
cfg=json.loads((p/'config.json').read_text());assert cfg['chunk_size']==60 and cfg['input_features']['observation.state']['shape']==[7] and cfg['output_features']['action']['shape']==[7]
for role in ('workspace','wrist'):assert cfg['input_features']['observation.images.'+role]['shape']==[3,480,640]
train=json.loads((run/'training_config.json').read_text());dataset=Path(train['dataset_manifest']).parent
assert json.loads((run/'normalization_train_only.json').read_text())==json.loads((dataset/'normalization_train_only.json').read_text())
for name in ('shadow_model.py','act_dh_physical_rollout.py'):ast.parse((base/'dh-act7-shadow'/name).read_text(encoding='utf-8-sig'))
print('CLEAN58_BEST_MODEL_AND_NORMALIZATION_BINDING=PASS step=50000 state=7 action=7 chunk=60 RGB=640x480')
