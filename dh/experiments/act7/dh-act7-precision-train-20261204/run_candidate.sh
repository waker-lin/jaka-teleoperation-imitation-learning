#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="$HOME/data/jaka_trial_20261201/act7_train"
STEPS="${1:-100}"
[[ "$STEPS" == 100 || "$STEPS" == 1000 || "$STEPS" == 10000 ]] || { echo 'Use 100, 1000 for intermediate evaluation, or 10000'; exit 2; }
if pgrep -u "$(id -u)" -f '[/](act_dh_physical_rollout|shadow_model)[.]py' >/dev/null; then
 echo 'Finish robot/model trials before GPU training.'; exit 2
fi
"$HOME/.venvs/embodied-hand-lab/bin/python" "$HERE/prepare_candidate.py"
sudo -v
OUT="$(mktemp -d "$BASE/precision-candidate-20261204-XXXXXXXX")"
echo "CANDIDATE_OUTPUT=$OUT; OFFLINE_ONLY; UPDATES=$STEPS"
sudo docker run --rm --runtime=nvidia --network none --shm-size=4g \
 --user "$(id -u):$(id -g)" \
 -e HOME=/tmp -e USER=user01 -e LOGNAME=user01 -e PYTHONDONTWRITEBYTECODE=1 \
 -e PYTHONPATH=/runtime_deps -e TORCH_HOME=/cache/torch \
 -e JAKA_DATASET_ROOT="$HOME/data/jaka_dh_datasets/dh7_clean_20261203_2e50ebe0" \
 -e JAKA_INIT_POLICY=/out/clean58_run_20261130_042515_28143/step_050000/policy \
 -v "$HOME/data:$HOME/data:ro" -v "$BASE:/out:ro" \
 -v "$BASE/runtime_deps:/runtime_deps:ro" -v "$BASE/torch_home:/cache/torch:ro" \
 -v "$HERE:/scripts:ro" -v "$OUT:/work:rw" \
 --entrypoint python jaka-lerobot-dev:snapshot-before-raw-mount /scripts/train_precision_candidate.py \
 --steps "$STEPS" --batch-size 16 --output /work/run \
 2>&1 | tee "$OUT/train.log"
echo "PRECISION_CANDIDATE_RESULT=$OUT/run"
