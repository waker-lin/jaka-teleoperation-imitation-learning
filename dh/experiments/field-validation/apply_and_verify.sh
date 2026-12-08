#!/usr/bin/env bash
set -euo pipefail

ROOT="${1:-$PWD}"
PY="${PY:-$HOME/.venvs/embodied-hand-lab/bin/python}"

test -f "$ROOT/native/jaka_servo_worker/main.cpp"
test -f "$ROOT/tests/test_native_jaka_servo_worker.py"
test -x "$PY"

build_root="$HOME/.cache/embodied-hand-lab"
mkdir -p "$build_root"
build_dir="$(mktemp -d "$build_root/async-health-native-XXXXXX")"

cmake \
  -S "$ROOT/native/jaka_servo_worker" \
  -B "$build_dir" \
  -DCMAKE_BUILD_TYPE=Release
cmake --build "$build_dir" -j2

worker="$build_dir/jaka_servo_worker"
test -x "$worker"
"$worker" --help >/dev/null

cd "$ROOT"
JAKA_SERVO_WORKER="$worker" \
PYTHONPATH=src \
"$PY" -m pytest -q \
  tests/test_native_jaka_servo_worker.py \
  -k 'async_health or cycle_telemetry_uses_current_emitted_command_for_tracking'

printf 'NATIVE=%s\n' "$worker"
printf 'ASYNC_HEALTH_OFFLINE=PASS\n'
