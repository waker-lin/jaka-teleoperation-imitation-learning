#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="$HOME/data/jaka_trial_20261201/act7_train"
PY="$HOME/.venvs/embodied-hand-lab/bin/python"
MODEL="${1:-second}"
export ACT7_TEMPORAL_PROFILE="${ACT7_TEMPORAL_PROFILE:-standard}"
export ACT7_EXECUTION_MODE="${ACT7_EXECUTION_MODE:-temporal}"
case "$ACT7_EXECUTION_MODE" in temporal|chunk_commit) ;; *) echo "Unknown execution mode"; exit 2;; esac
if [[ "$ACT7_EXECUTION_MODE" == chunk_commit && "$ACT7_TEMPORAL_PROFILE" != standard ]]; then echo "Use standard profile with chunk_commit"; exit 2; fi
printf "CONTROL_MODE=%s\n" "$ACT7_EXECUTION_MODE"
case "$ACT7_TEMPORAL_PROFILE" in standard|short1s) ;; *) echo "Unknown temporal profile"; exit 2;; esac
printf "TEMPORAL_PROFILE=%s\n" "$ACT7_TEMPORAL_PROFILE"
if (( $# > 0 )); then shift; fi
case "$MODEL" in
 first) TRAIN=run_20261128_042324_17099; STEP=060000;;
 second) TRAIN=clean58_run_20261130_042515_28143; STEP=050000;;
 *) echo 'Usage: bash run_trial.sh first|second'; exit 2;;
esac
test -f "$BASE/$TRAIN/step_$STEP/policy/config.json"
test -f "$BASE/$TRAIN/normalization_train_only.json"
cd "$HOME/projects/jaka-edg8ms-capture-validated-20261126"
"$PY" "$HERE/test_dh_act_boundary.py"
"$PY" "$HERE/test_temporal_policy.py"
"$PY" "$HERE/test_profiles.py"
"$PY" "$HERE/test_chunk_policy.py"
"$PY" "$HERE/prepare_deployment.py"
if [[ "$(ulimit -r)" != unlimited ]] && (( $(ulimit -r) < 10 )); then sudo prlimit --pid "$$" --rtprio=10:10; fi
sudo -v
export ACT7_TRIAL_DURATION_SEC="${ACT7_TRIAL_DURATION_SEC:-60}"
# Outer capture must outlive preparation plus the full model trial.
export JAKA_DURATION_SEC="$("$PY" -c 'import math,os; print(math.ceil(float(os.environ["ACT7_TRIAL_DURATION_SEC"]))+20)')"
printf 'V4 ABSOLUTE-TIME TEMPORAL FUSION; MODEL=%s STEP=%s; duration=%ss\n' "$MODEL" "$STEP" "$ACT7_TRIAL_DURATION_SEC"
printf 'Controls arm and DH. Startup actively opens gripper: start EMPTY. Clear workspace, keep E-stop ready; q stops. Press Enter to start; Ctrl+C cancels.\n'
read -r
RUN="$(mktemp -d "$BASE/shadow-live-XXXXXXXX")"
export ACT7_SHADOW_DIR="$RUN"
NAME="act7-v4-$(basename "$RUN")"
IMAGE='jaka-lerobot-dev:snapshot-before-raw-mount'
[[ "$(sudo docker image inspect "$IMAGE" --format '{{.Id}}')" == 'sha256:150b3af40810b763ce54ecdf8ff927dde3a36b00f5946feb9617ae823f5e8f1e' ]]
cleanup(){ touch "$RUN/stop"; sudo docker stop -t 10 "$NAME" >/dev/null 2>&1 || true; printf 'SHADOW_OUTPUT=%s\n' "$RUN"; }
trap cleanup EXIT
sudo docker run -d --rm --name "$NAME" --runtime=nvidia --network none --shm-size=1g --user "$(id -u):$(id -g)" \
 -e HOME=/tmp -e USER=user01 -e LOGNAME=user01 -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONPATH=/runtime_deps -e TORCH_HOME=/cache/torch \
 -v "$BASE:/out:ro" -v "$BASE/runtime_deps:/runtime_deps:ro" -v "$BASE/torch_home:/cache/torch:ro" \
 -v "$HERE:/shadow:ro" -v "$RUN:$RUN:rw" --entrypoint python "$IMAGE" /shadow/shadow_model.py --input "$RUN" \
 --checkpoint "/out/$TRAIN/step_$STEP/policy" --normalization "/out/$TRAIN/normalization_train_only.json" >/dev/null
READY=0
for i in $(seq 1 90); do
 sudo docker logs "$NAME" >"$RUN/model.stdout.txt" 2>&1
 if grep -q SHADOW_MODEL_READY "$RUN/model.stdout.txt"; then READY=1; break; fi
 if [[ "$(sudo docker inspect -f '{{.State.Running}}' "$NAME" 2>/dev/null || true)" != true ]]; then cat "$RUN/model.stdout.txt"; exit 1; fi
 sleep 1
done
[[ "$READY" == 1 ]] || { cat "$RUN/model.stdout.txt"; exit 1; }
echo "SHADOW_OUTPUT=$RUN"
JAKA_DATA_ROOT="$RUN/capture" bash "$HERE/capture_model.sh" "$@"
sudo docker logs "$NAME" >"$RUN/model.stdout.txt" 2>&1 || true
