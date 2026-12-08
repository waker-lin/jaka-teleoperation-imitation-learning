#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="$HOME/data/jaka_trial_20261201/act7_train"
PY="$HOME/.venvs/embodied-hand-lab/bin/python"
if pgrep -u "$(id -u)" -f '[/](act_dh_physical_rollout|shadow_model)[.]py' >/dev/null; then
 echo 'Finish robot/model trials before offline GPU evaluation.'; exit 2
fi
sudo -v
OUT="$(mktemp -d "$BASE/tcp-eval-20261204-XXXXXXXX")"
echo "TCP_EVAL_OUTPUT=$OUT"
sudo docker run --rm --runtime=nvidia --network none --shm-size=1g \
 --user "$(id -u):$(id -g)" \
 -e HOME=/tmp -e USER=user01 -e LOGNAME=user01 -e PYTHONDONTWRITEBYTECODE=1 \
 -e PYTHONPATH=/runtime_deps -e TORCH_HOME=/cache/torch \
 -v "$HOME/data:$HOME/data:ro" -v "$BASE:/out:ro" \
 -v "$BASE/runtime_deps:/runtime_deps:ro" -v "$BASE/torch_home:/cache/torch:ro" \
 -v "$HERE:/scripts:ro" -v "$OUT:/work:rw" \
 --entrypoint python jaka-lerobot-dev:snapshot-before-raw-mount /scripts/predict_grasp.py \
 2>&1 | tee "$OUT/predict.log"
"$PY" "$HERE/evaluate_tcp.py" --input "$OUT" | tee "$OUT/tcp_eval.log"
