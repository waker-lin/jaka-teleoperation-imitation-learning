#!/usr/bin/env bash
set -euo pipefail
ROOT="${1:-$HOME/projects/jaka-edg8ms-capture-validated-20261126}"
PY="${PY:-$HOME/.venvs/embodied-hand-lab/bin/python}"
cd "$ROOT"
PYTHONPATH=src "$PY" -m pytest -q \
  tests/test_dh_feedback_sidecar.py \
  tests/test_dh_state7.py \
  tests/test_dh_collection.py \
  tests/test_single_episode_dataset.py \
  tests/test_configs.py
printf 'STATE7_DATA_OVERLAY_TEST=PASS\n'
