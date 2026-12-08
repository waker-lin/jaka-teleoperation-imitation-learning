# JAKA + DH 7-D data contract

The training contract follows the data layout of
`https://github.com/brVrzl/embodied-hand-lab`, with the hand channels reduced
from the RH56 six-dimensional layout to one DH channel.

## Tensors

```text
observation.state[0:6] = JAKA J1..J6 measured joint angles, rad
observation.state[6]   = DH reported position / 1000

action[0:6]            = JAKA J1..J6 accepted absolute joint targets, rad
action[6]              = DH target, 0=closed and 1=open
```

Each frame also stores workspace RGB and wrist RGB in the same row order as
`frames.parquet`.

The DH state is read from the JAKA controller's cached TIO registers by the
native control worker's existing controller connection. The SDK does not
expose a DH device sample timestamp, so provenance keeps:

```text
dh_state_timestamp_semantics = controller_query_completion_not_device_sample
dh_device_freshness_verified = false
freshness_verified = false
device_sample_ns = null
```

The native worker polls the read-only register cache every approximately
50 ms. The request and response completion timestamps are emitted in
`dh_cached_feedback` in every native cycle row. Collection uses only a row
whose `query_end_ns` is at or before the camera sample timestamp and whose
query completed within the previous 100 ms.

The independent sidecar remains available only as an explicit diagnostic
mode. The production path never opens a second JAKA controller client.

## Live collection

Run from the validated EDG 8 ms capture baseline. Build the native worker
source into a separate directory first; do not overwrite the validated
binary.

```bash
cd /home/user01/projects/jaka-edg8ms-capture-validated-20261126

cmake -S native/jaka_servo_worker \
  -B build/state7_native_cache \
  -DCMAKE_BUILD_TYPE=Release
cmake --build build/state7_native_cache -j

strings build/state7_native_cache/jaka_servo_worker |
  grep -F JAKA_DH_FEEDBACK_CACHE
```

The final `grep` must print the variable name. An older validated binary does
not contain this source revision and must not be used for state7 collection.

```bash
cd /home/user01/projects/jaka-edg8ms-capture-validated-20261126

sudo prlimit --pid "$$" --rtprio=10:10

PY="$HOME/.venvs/embodied-hand-lab/bin/python"
XROBO_SDK="$HOME/.cache/embodied-hand-lab-xrobo/unpacked/opt/apps/roboticsservice/SDK/arm64/libPXREARobotSDK.so"
COMPAT="$PWD/edg-mode-compat/compat.so"
NATIVE="$PWD/build/state7_native_cache/jaka_servo_worker"

test -f "$XROBO_SDK"
test -x "$NATIVE"

LD_PRELOAD="$COMPAT" \
JAKA_EDG_COMPAT_IP=192.168.71.50 \
JAKA_EDG_COMPAT_CLIENT_IP=192.168.71.19 \
env -u JAKA_DH_TARGET_SOCKET \
    -u JAKA_DH_MANUAL_STOP \
PYTHONUNBUFFERED=1 PYTHONPATH=src \
"$PY" tools/quest_jaka_collect_dh_morning.py \
  --runtime-config configs/data_collection/xrobo_dh8_capture_verified.yaml \
  --xrobo-sdk "$XROBO_SDK" \
  --native-worker "$NATIVE" \
  --dh-feedback-source native-cache \
  --task "Pick up a vegetable and place it in the box"
```

Recording does not start until native telemetry, a successful DH command,
and fresh valid same-session DH controller-cache feedback are all available.
Missing or stale feedback rejects recording and later prevents materialization
instead of filling the missing state channel with commanded values.

The explicit legacy diagnostic mode still requires
`--dh-feedback-source sidecar --jaka-feedback-sdk ...`. Do not use it while
the arm is moving on the production path.

Capture keys are entered with a trailing newline:

```text
r = start recording
s = mark the reviewed episode successful
f = mark failure
d = discard
q = finish the session
```

## Materialize and validate

```bash
cd /home/user01/projects/jaka-edg8ms-capture-validated-20261126

PY="$HOME/.venvs/embodied-hand-lab/bin/python"
SESSION="$PWD/data/dh_episodes/session_YYYYMMDD_HHMMSS_PID"
EPISODE="$SESSION/episodes/episode_000001"
OUT="$HOME/jaka-state7-derived-$(date +%Y%m%d_%H%M%S)"

DERIVED="$(
  PYTHONPATH=src "$PY" -m episode_dataset.cli materialize-dh \
    "$EPISODE" "$OUT" --reviewed-success
)"

PYTHONPATH=src "$PY" -m episode_dataset.cli validate "$DERIVED"
```

Successful state7 materialization requires:

```text
dataset_profile = jaka_dh_7d_v1
observation.state shape = [N, 7]
action shape = [N, 7]
audit/dh_feedback.jsonl rows = N
```

## Training exports

ACT HDF5:

```bash
PYTHONPATH=src "$PY" -m episode_dataset.cli export \
  "$DERIVED" act-hdf5 "$HOME/jaka-state7.hdf5"
```

LeRobot v3 requires the current official package:

```bash
"$PY" -m pip install "lerobot[dataset]>=0.6,<0.7"

PYTHONPATH=src "$PY" -m episode_dataset.cli export \
  "$DERIVED" lerobot-v3 "$HOME/jaka-state7.lerobot" \
  --repo-id local/jaka_state7

PYTHONPATH=src "$PY" -m episode_dataset.cli smoke-lerobot-v3 \
  "$HOME/jaka-state7.lerobot" \
  --repo-id local/jaka_state7 \
  --state-dim 7 \
  --action-dim 7
```
