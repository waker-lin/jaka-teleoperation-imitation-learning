#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="$HOME/data/jaka_trial_20261201/act7_train"
PY="$HOME/.venvs/embodied-hand-lab/bin/python"
if [[ "$(ulimit -r)" != unlimited ]] && (( $(ulimit -r) < 10 )); then sudo prlimit --pid "$$" --rtprio=10:10; fi
sudo -v
export ACT7_TRIAL_DURATION_SEC="${ACT7_TRIAL_DURATION_SEC:-60}"
# Outer capture must outlive preparation plus the full model trial.
export JAKA_DURATION_SEC="$("$PY" -c 'import math,os; print(math.ceil(float(os.environ["ACT7_TRIAL_DURATION_SEC"]))+20)')"
"$PY" "$HERE/prepare_deployment.py"
"$PY" "$HERE/test_dh_act_boundary.py"
printf "CLEAN58 STEP50000 model controls arm + gripper for at most ${ACT7_TRIAL_DURATION_SEC} seconds, original runtime velocity limits. V3: startup actively OPENS the gripper while arm holds measured pose. Start with EMPTY gripper. Clear workspace; keep E-stop ready. Press Enter to start, Ctrl+C cancels.\n"
read -r
RUN="$(mktemp -d "$BASE/shadow-live-XXXXXXXX")"
export ACT7_SHADOW_DIR="$RUN"
NAME="act7-shadow-$(basename "$RUN")"
IMAGE='jaka-lerobot-dev:snapshot-before-raw-mount'
[[ "$(sudo docker image inspect "$IMAGE" --format '{{.Id}}')" == 'sha256:150b3af40810b763ce54ecdf8ff927dde3a36b00f5946feb9617ae823f5e8f1e' ]]
cleanup(){ touch "$RUN/stop"; sudo docker stop -t 10 "$NAME" >/dev/null 2>&1 || true; printf 'SHADOW_OUTPUT=%s\n' "$RUN"; }
trap cleanup EXIT
sudo docker run -d --rm --name "$NAME" --runtime=nvidia --network none --shm-size=1g --user "$(id -u):$(id -g)" \
 -e HOME=/tmp -e USER=user01 -e LOGNAME=user01 -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONPATH=/runtime_deps -e TORCH_HOME=/cache/torch \
 -v "$BASE:/out:ro" -v "$BASE/runtime_deps:/runtime_deps:ro" -v "$BASE/torch_home:/cache/torch:ro" \
 -v "$HERE:/shadow:ro" -v "$RUN:$RUN:rw" --entrypoint python "$IMAGE" /shadow/shadow_model.py --input "$RUN" --checkpoint /out/clean58_run_20261130_042515_28143/step_050000/policy --normalization /out/clean58_run_20261130_042515_28143/normalization_train_only.json >/dev/null
READY=0
for i in $(seq 1 90); do
 sudo docker logs "$NAME" >"$RUN/model.stdout.txt" 2>&1
 if grep -q SHADOW_MODEL_READY "$RUN/model.stdout.txt"; then READY=1; break; fi
 if [[ "$(sudo docker inspect -f '{{.State.Running}}' "$NAME" 2>/dev/null || true)" != true ]]; then cat "$RUN/model.stdout.txt"; exit 1; fi
 sleep 1
done
[[ "$READY" == 1 ]] || { cat "$RUN/model.stdout.txt"; exit 1; }
echo 'MODEL_READY; DH7 closed-loop test. Host executor sends validated model targets; model container has no command access.'
echo "SHADOW_OUTPUT=$RUN"
JAKA_DATA_ROOT="$RUN/capture" bash "$HERE/capture_model.sh" "$@"
sudo docker logs "$NAME" >"$RUN/model.stdout.txt" 2>&1 || true
"$PY" - "$RUN" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);f=p/'predictions.jsonl';rows=[json.loads(s) for s in f.read_text().splitlines()] if f.exists() else []
r={'prediction_count':len(rows),'command_authority':False,'status':'recorded_requires_review' if rows else 'NO_VALID_PREDICTIONS','output':str(p)}
(p/'summary.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
PY
