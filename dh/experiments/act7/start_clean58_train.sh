#!/usr/bin/env bash
set -euo pipefail
BASE="$HOME/data/jaka_trial_20261201/act7_train"
"$HOME/.venvs/embodied-hand-lab/bin/python" -c 'import json; from pathlib import Path; p=Path.home()/"data/jaka_dh_datasets/dh7_clean_20261203_2e50ebe0"; s=json.loads((p/"summary.json").read_text()); assert s["status"]=="ready" and s["episodes"]==58 and s["all_alignment_pass"]; print("CLEAN58_DATASET_READY=PASS")'
IMAGE='jaka-lerobot-dev:snapshot-before-raw-mount'
EXPECTED='sha256:150b3af40810b763ce54ecdf8ff927dde3a36b00f5946feb9617ae823f5e8f1e'
[[ "$(sudo docker image inspect "$IMAGE" --format '{{.Id}}')" == "$EXPECTED" ]] || { echo 'Pinned image mismatch'; exit 1; }
printf '%s  %s\n' f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec "$BASE/torch_home/hub/checkpoints/resnet18-f37072fd.pth" | sha256sum --check
# Refuse a second simultaneous launch of this trial.
if sudo docker ps --format '{{.Names}}' | grep -q '^jaka-act7-trial-'; then
  echo 'An ACT7 trial is already running; inspect it before launching another.' >&2
  exit 1
fi
COMMON=(--runtime=nvidia --network none --shm-size=4g --user "$(id -u):$(id -g)"
 -e JAKA_DATASET_ROOT=/home/user01/data/jaka_dh_datasets/dh7_clean_20261203_2e50ebe0
 -e HOME=/tmp -e USER=user01 -e LOGNAME=user01 -e PYTHONDONTWRITEBYTECODE=1
 -e PYTHONPATH=/runtime_deps -e TORCH_HOME=/cache/torch
 -e TORCHINDUCTOR_CACHE_DIR=/tmp/act7_inductor -e TRITON_CACHE_DIR=/tmp/act7_triton
 -v "$HOME/data:$HOME/data:ro" -v "$BASE:/out:rw"
 -v "$BASE/runtime_deps:/runtime_deps:ro" -v "$BASE/torch_home:/cache/torch:ro")
sudo docker run --rm "${COMMON[@]}" --entrypoint python "$IMAGE" -c 'import h5py,numpy,torch,torchvision,importlib.metadata; from lerobot.policies.act.modeling_act import ACTPolicy; assert importlib.metadata.version("lerobot")=="0.6.2"; assert torch.cuda.is_available(); print("DEPENDENCIES_GPU=PASS",h5py.__version__,numpy.__version__,torch.__version__,torch.cuda.get_device_name(0))'
RUN="clean58_run_$(date +%Y%m%d_%H%M%S)_${RANDOM}"
NAME="jaka-act7-trial-${RUN}"
sudo docker run -d --name "$NAME" "${COMMON[@]}" --entrypoint python "$IMAGE" \
 /out/train_act7_clean58.py --steps 100000 --batch-size 16 --output "/out/$RUN"
sudo systemd-run --unit="act7-inhibit-${RUN}" --collect \
 /usr/bin/systemd-inhibit --what=sleep:idle --mode=block \
 --why="ACT7 offline training" /usr/bin/docker wait "$NAME"
printf '%s\n' "$NAME" > "$BASE/latest-container.txt"
printf '%s\n' "$BASE/$RUN" > "$BASE/latest-run.txt"
printf '\nTRAINING_CONTAINER=%s\nOUTPUT=%s\n' "$NAME" "$BASE/$RUN"
printf 'View logs: sudo docker logs -f %s\n' "$NAME"
printf 'The first 100 updates verify full-batch training and checkpoint reload. This is offline training only.\n'
