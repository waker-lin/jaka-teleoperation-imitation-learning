import json
from pathlib import Path
import numpy as np
p=Path.home()/'data/jaka_trial_20261201/act7_train/shadow-live-nyqRjXgZ'
r=[json.loads(s) for s in (p/'predictions.jsonl').read_text().splitlines()]
c=[json.loads(s) for s in (p/'commands.jsonl').read_text().splitlines()]
for x in c[-5:]:print('LAST_COMMAND_DH',round((x['now_ns']-c[0]['now_ns'])/1e9,3),x['action'][6])
for x in r[-3:]:
 a=np.array(x['action_chunk_raw']);print('LAST_FORECAST_DH',dict(first=float(a[0,6]),last=float(a[-1,6]),minimum=float(a[:,6].min()),maximum=float(a[:,6].max())))
