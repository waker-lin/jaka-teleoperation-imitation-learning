# XRobo device-clock compatibility v2

This overlay changes only the XRobo input path used by the original
125 Hz JAKA arm controller. It does not modify the native worker, speed,
acceleration, jerk, tracking, collision, singularity, watchdog, stale-input,
or servo timing limits.

## Correction in v2

The v1 adapter used device timestamp deltas without a bound. A 90 Hz XRobo
source and the host callback clock can drift by about 2%. In the captured
9.1 s fault session this accumulated to roughly 199 ms of hidden
interpolation lag.

v2 keeps the device timestamp for local burst smoothing, but constrains its
mapped time to within 50 ms of the host monotonic receive clock. Freshness,
stale detection, clutch handling, and safety still use host receive time.
Timestamps remain strictly increasing.

The captured stream contains 821 tracking frames. Replaying the timestamp
mapping at 60 Hz reduced the largest interpolated angular target rate from
approximately 6.2 rad/s with host-arrival timestamps to approximately
2.5 rad/s with the v2 device timeline. That value remains below the existing
5.0 rad/s safety boundary.

## Files

```text
src/quest_jaka_sim/smooth_session.py
tests/test_xrobo_input_observer.py
tools/quest_jaka_xrobo_arm.py
edg-mode-compat/compat.c
```

## Install on Thor

Run from the original-arm repository root:

```bash
tar -xzf /tmp/jaka-original-xrobo-device-clock-v2.tar.gz \
  -C "$HOME/projects/embodied-hand-lab-arm-baseline-20261123-proxy"
```

## Offline validation

```bash
cd "$HOME/projects/embodied-hand-lab-arm-baseline-20261123-proxy"

test -x .venv/bin/python

PYTHONPATH=src .venv/bin/python -m pytest -q \
  tests/test_xrobo_input_observer.py

PYTHONPATH=src .venv/bin/python -m py_compile \
  src/quest_jaka_sim/smooth_session.py \
  tools/quest_jaka_xrobo_arm.py

PYTHONPATH=src .venv/bin/python edg-mode-compat/test_offline.py
```

Expected:

```text
14 passed
```

On Windows the wrapper-signature test is skipped because it imports Python's
Unix-only `resource` module. It runs and passes on Thor. The final line from
the EDG compatibility test is:

```text
EDG_MODE_OFFLINE=PASS; no controller connection performed
```

## Live validation

The XRobo adapter changes input only. The original native worker and its
existing EDG compatibility mechanism remain authoritative. The included
compatibility layer changes only the controller-specific
`set_edg_stat_port` request that previously returned error code 2:

```bash
cd "$HOME/projects/embodied-hand-lab-arm-baseline-20261123-proxy"

SDK="$HOME/.cache/embodied-hand-lab-xrobo/unpacked/opt/apps/roboticsservice/SDK/arm64/libPXREARobotSDK.so"
COMPAT="$PWD/edg-mode-compat/compat.so"

test -f "$SDK"
test -f "$COMPAT"

LD_PRELOAD="$COMPAT" \
JAKA_EDG_COMPAT_IP=192.168.71.50 \
JAKA_EDG_COMPAT_CLIENT_IP=192.168.71.19 \
env -u JAKA_DH_TARGET_SOCKET -u JAKA_DH_MANUAL_STOP \
PYTHONUNBUFFERED=1 PYTHONPATH=src \
  .venv/bin/python tools/quest_jaka_xrobo_arm.py \
    --runtime-config configs/data_collection/xrobo_original_arm_follow.yaml \
    --xrobo-sdk "$SDK" \
    --xrobo-raw-log "$PWD/logs/xrobo-device-clock-v2-$(date +%Y%m%d_%H%M%S).jsonl"
```

The runtime YAML owns the 30 second bounded test duration. Hold the right
Grip to engage the arm. Release Grip to pause. Press Ctrl+C for the operator
stop.

## Acceptance criteria

The run is useful only when all of these hold:

- no startup failure before `connected`;
- `hard_timing_misses=0`;
- `controller_error_code=0`;
- `controller_collision=false`;
- `controller_emergency_stop=false`;
- no `sustained increasing wrist tracking lag before SDK call`;
- motion has no visible burst, stop, or catch-up jump while moving slowly;
- release the right Grip pauses motion and pressing it again resumes without a
  jump.

Export the new run for analysis:

```bash
SESSION_DIR="$HOME/projects/embodied-hand-lab-arm-baseline-20261123-proxy"

tar -czf /tmp/jaka-xrobo-device-clock-v2-result.tar.gz \
  -C "$SESSION_DIR" \
  logs/*.jsonl \
  logs/*.json \
  logs/xrobo-device-clock-v2-*.jsonl
```
