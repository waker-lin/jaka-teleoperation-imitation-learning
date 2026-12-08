#!/usr/bin/env bash
set -euo pipefail
ROOT='/home/user01/projects/jaka-edg8ms-capture-validated-20261126'
PY="${PYTHON:-$HOME/.venvs/embodied-hand-lab/bin/python}"
cd "$ROOT"
"$PY" tools/capture_state7_guard.py --offline
NATIVE="$("$PY" - "$ROOT" <<'PY'
import hashlib,json,sys
from pathlib import Path
doc=json.loads((Path.home()/'.cache/embodied-hand-lab/health-repair-20261127-selected.json').read_text())
assert doc['offline_health_tests_passed'] is True
assert Path(doc['project']).resolve()==Path(sys.argv[1]).resolve()
worker=Path(doc['worker']); data=worker.read_bytes()
assert hashlib.sha256(data).hexdigest()==doc['worker_sha256']
assert b'controller_health_monitor_async' in data and b'JAKA_DH_FEEDBACK_CACHE' in data
print(worker)
PY
)"
RT_LIMIT="$(ulimit -r)"
if [[ "$RT_LIMIT" != unlimited ]] && (( RT_LIMIT < 10 )); then
  printf 'Run first: sudo prlimit --pid "$$" --rtprio=10:10\n' >&2
  exit 64
fi
SDK="$HOME/.cache/embodied-hand-lab-xrobo/unpacked/opt/apps/roboticsservice/SDK/arm64/libPXREARobotSDK.so"
SDKROOT="$ROOT/third_party/jaka_sdk/v2.2.7/linux"
LIB="$SDKROOT/python3/aarch64-linux-gnu"
SOURCE="$ROOT/tools/dh_feedback_refresh.cpp"
SOURCE_HASH="$(sha256sum "$SOURCE" | cut -d' ' -f1)"
CACHE="$HOME/.cache/embodied-hand-lab/dh-feedback-refresh-$SOURCE_HASH"
if [[ ! -x "$CACHE/refresh" ]]; then
  mkdir -p "$CACHE"
  g++ -std=c++17 "$SOURCE" -I "$SDKROOT/c_cpp/inc_of_c++" \
    -L "$LIB" -Wl,-rpath,"$LIB" -ljakaAPI -pthread -o "$CACHE/refresh"
fi
# Refresh only the three existing input signals before teleoperation starts.
# Do not run this launcher while another robot session is active.
LD_LIBRARY_PATH="$LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" timeout 20s "$CACHE/refresh" 192.168.71.50
printf 'SELECTED_ASYNC_WORKER=%s\n' "$NATIVE"
exec env -u JAKA_DH_FEEDBACK_CACHE -u JAKA_DH_TARGET_SOCKET -u JAKA_DH_MANUAL_STOP \
  LD_LIBRARY_PATH="$LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
  LD_PRELOAD="$ROOT/edg-mode-compat/compat.so" \
  JAKA_EDG_COMPAT_IP=192.168.71.50 JAKA_EDG_COMPAT_CLIENT_IP=192.168.71.19 \
  PYTHONUNBUFFERED=1 PYTHONPATH=src \
  "$PY" '/home/user01/data/jaka_trial_20261201/act7_train/dh-act7-executor-v31-20261204/capture_shadow.py' \
    --runtime-config configs/data_collection/xrobo_dh8_capture_verified.yaml \
    --xrobo-sdk "$SDK" --native-worker "$NATIVE" --dh-feedback-source native-cache \
    --duration-sec "${JAKA_DURATION_SEC:-60}" \
    --root "${JAKA_DATA_ROOT:-$HOME/data/jaka_dh_episodes}" \
    --task "${JAKA_TASK:-Pick up a vegetable and place it in the box}" "$@"
