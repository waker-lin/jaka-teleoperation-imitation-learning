# DH gripper and dual RGB collection

This operator entry extends the validated CCW90 60-second DH live baseline.
Mapping, IK, transport period, velocity limits, and target transition shaping
are retained. The Python and native duration gates can be disabled explicitly
with `--manual-stop`; watchdog, controller, input and motion checks still apply.

The reference repository's `ProcessCamera`, RealSense adapter, shared memory
ring and non-control CPU placement are reused. The RH56 six-channel hand schema
is deliberately not used for this one-axis DH tool. The first deliverable is
`jaka_dh_raw_session.v1` / `jaka_dh_raw_episode.v1`, not a ready-to-train LeRobot
dataset. DH command values must never be passed off as measured jaw positions.

## Setup and offline checks

Install into a separate worktree with the supplied `install-thor.sh`. Keep the
working `jaka-ccw90-dh-live` directory intact. The installer validates its code
against the archived live version before copying its tracked local changes.
It does not start hardware.

```bash
cd "$HOME/projects/jaka-ccw90-dh-collect"
PYTHONPATH=src "$HOME/.venvs/embodied-hand-lab/bin/python" -m pytest -q \
  tests/test_dh_collection.py tests/test_single_episode_dataset.py \
  tests/test_episode_dataset_sync.py
```

## Camera-only segmentation check

This command opens only the cameras. It does not connect to Quest or JAKA.

```bash
cd "$HOME/projects/jaka-ccw90-dh-collect"
PYTHONPATH=src "$HOME/.venvs/embodied-hand-lab/bin/python" \
  tools/quest_jaka_collect_dh.py \
  --runtime-config configs/data_collection/thor_xrobo_dh_workspace_ccw90_diagnostic_60s.yaml \
  --task "Pick up a block and place it at the marked position" \
  --cameras-only
```

Wait for `CAMERAS_READY`. Type `r` then Enter; wait for `CAPTURE ... recording`.
After five seconds, type `s` then Enter; wait for `saved`. Type `q` then Enter.
Inspect both videos under the printed `SESSION_SAVED` directory. Camera-only
sessions intentionally have no robot alignment index or valid training labels.

## Live collection

Stop other robot and camera programs. Check the workspace, cable clearance,
controller alarms and emergency stop access as for the working live demo.
DH must already be initialized; startup can request a refresh of the existing
`init` signal but never automatically initializes the jaw. There is exactly
one JAKA owner: the native ServoJ/DH worker.

```bash
cd "$HOME/projects/jaka-ccw90-dh-collect"
SDK="$HOME/.cache/embodied-hand-lab-xrobo/unpacked/opt/apps/roboticsservice/SDK/arm64/libPXREARobotSDK.so"
PYTHONUNBUFFERED=1 PYTHONPATH=src \
"$HOME/.venvs/embodied-hand-lab/bin/python" tools/quest_jaka_collect_dh.py \
  --runtime-config configs/data_collection/thor_xrobo_dh_workspace_ccw90_diagnostic_60s.yaml \
  --xrobo-sdk "$SDK" \
  --task "Pick up a block and place it at the marked position" \
  --operator user01
```

The cameras start first. Press Enter at the prompt to start teleoperation.
Wait until `robot_stream_fresh=True`. Use the same Grip and Trigger sequence as
the existing live demo. The original teleoperation output is written to
`control/teleop.stdout.txt`; use another terminal to read it if startup fails.

Commands are terminal lines (letter **then Enter**):

| Command | Result |
| --- | --- |
| r | Begin a new episode; requires recent native telemetry in live mode |
| s | Finish and save with operator success label |
| f | Finish and save with operator failure label |
| d | Finish and mark discarded; retained for inspection, excluded from training candidates |
| q / Ctrl+C | End the session and clean up; an unfinished episode becomes interrupted |

Wait for the recording/saved acknowledgement before continuing. Releasing the
arm Grip pauses following but never ends an episode. There is no 60-second
session limit, including when the source YAML filename contains `60s`.
Verify operation beyond 60 seconds before doing repeated demonstrations.
Continuous raw control/Quest logging uses disk throughout the session.

## Files and interpretation

```
session_.../
  session.json                 outcome, timing, control errors and task
  runtime.yaml                 runtime and camera configuration snapshot
  source.patch                 tracked local source changes
  control/                     session-wide Quest, events, native cycles and metrics
  episodes/episode_000001/
    episode.json               operator outcome, exact boundaries and camera profiles
    workspace/{rgb.mp4,frames.jsonl}
    wrist/{rgb.mp4,frames.jsonl}
    samples.jsonl              derived 30 Hz causal index, generated on session exit
    quality.json               missing/stale data, review and session failure information
```

Do not move an episode directory away from its session `control` directory:
the original native and accepted-target records are shared across the session.
Video playback time is not the authoritative sample time: `frames.jsonl` keeps
the original host acquisition timestamps, frame numbers and source clock domains.

The index uses the most recent camera/native record at or before each slot.
Native availability is the latest of command completion, cycle completion and
DH completion; a later DH result cannot leak into an earlier slot. Actual
measured-state acquisition time is kept separately. Initial slots may lack a
camera frame immediately after `r`; they are flagged, never filled from the
future. A known DH command may carry across episode boundaries, but measured
DH position is always null in this version. Accepted targets remain in the
session events log; emitted targets and measured joints are in native cycles.

All episodes start with `training_ready=false`. Inspect videos, timing gaps,
native metrics (including timing misses/tracking) and controller outcomes before
promoting demonstrations to any training set. A success key is only an operator
label, not evidence of synchronization or robot health. Hand-eye calibration,
depth, and live GUI preview are outside this first RGB collection entry. Closed
raw archives can be materialized and exported for ACT or LeRobot after review.

Camera errors close the active episode as invalid and prohibit new recording;
the operator remains in control of robot teleoperation and can quit explicitly.
The native telemetry queue is bounded and nonblocking; overflow/write failure
invalidates the session at shutdown rather than blocking the ServoJ producer.
Hard process termination may leave `.partial` files, which are never promoted.

## Offline DH session audit

## Shared raw writer DH profile

The existing `ControlSample` and `RawEpisodeWriter` support the explicit
`dataset_profile="jaka_dh_7d_v1"`. Both use six measured arm joints plus one
measured jaw position for state, and six accepted joint targets plus one jaw
target for action. DH positions are normalized to [0, 1]; divide the device
0..1000 values by 1000 at the adapter boundary. RH56 remains the default 12-D
profile. Never copy a DH scalar into RH56 channels.

DH measurements require `hand_source="measured"` and a verified acquisition
timestamp under `source_timestamps_ns["dh_position"]`, with matching
`source_timestamp_domains["dh_position"]="host_monotonic_ns"`. Maximum age is
100 ms and future samples are rejected. Cached query timestamps do not satisfy
this contract. The raw writer persists these source records in
`audit/dh_feedback.jsonl`; deep validation checks them against the Parquet rows.

The ACT HDF5 export supports strict seven-state/seven-action raw episodes with
two RGB image datasets. A policy using this profile must also use seven state
and action dimensions. The live collector currently produces
`jaka_dh_raw_episode.v1` archives; the causal converter below is the supported
bridge to the shared raw writer. Current DH feedback is a controller cache
without a verified device acquisition timestamp, so it is not promoted to
measured state.

## Audit command

## Arm-state-only training view

`jaka_dh_armstate6_action7_v1` explicitly uses six measured arm joints as
observation and six accepted arm targets plus one DH target as action. It does
not require or invent measured jaw state, arm velocity, or TCP observation.
Joint units are radians; DH target is the device position divided by 1000,
with larger values meaning more open. Training and deployment must both use
state dimension 6 and action dimension 7.

Use the existing dataset CLI to materialize a closed successful raw episode:

```bash
PYTHONPATH=src python -m episode_dataset.cli materialize-dh \
  data/dh_episodes/session_.../episodes/episode_000002 \
  data/dh_training_candidates
```

The converter reuses `RawEpisodeWriter`, the deep validator, and the ACT HDF5
exporter. It trims only the initial unavailable prefix; missing interior data
is rejected. Arm labels come from causal accepted events with
`output_applied=true`, rather than emitted points or speculative destinations.
Every accepted + applied control event must carry the exact six-joint
`accepted_joint_target_rad` vector and its host `accepted_target_available_ns`.
The live producer writes both on every accepted tick; materialization uses the
availability timestamp for causal selection and fails closed if the newest
event omits the vector instead of silently reusing an older action.
Videos are causally selected and written frame-for-row, with original sample,
camera, exact seven-dimensional action and target provenance in
`audit/source_alignment.jsonl`. Original sessions are never modified, and
outputs must be outside the source session.

Sessions recorded before the action-provenance fix can omit the arm-target
vector in otherwise accepted events. They are not silently repaired by
default. After confirming that the session has one native cycle stream and
reviewing the episode, explicitly recover the six arm actions from the native
`active_segment_destination_rad` values:

```bash
PYTHONPATH=src python -m episode_dataset.cli materialize-dh \
  RAW_EPISODE OUTPUT_ROOT \
  --arm-action-source native_destination \
  --reviewed-success
```

This legacy recovery excludes startup-hold cycles before
`resampler_to_sequence > 0`, keeps the first record causal by native completion
time, and records `arm_action_source=native_destination`, the target packet
sequence and the full 7-D action in provenance. New recordings should use the
default `accepted_event` source.

After reviewing the full video, crop irrelevant preparation and reset holds from
the derived view with `--start-frame` and `--end-frame`. Indices are zero-based
absolute `samples.jsonl` row numbers, matching the source episode and avoiding
an offset near camera frame numbers. Both endpoints are inclusive:

```bash
PYTHONPATH=src python -m episode_dataset.cli materialize-dh \
  RAW_EPISODE OUTPUT_ROOT \
  --start-frame 750 --end-frame 2700 \
  --reviewed-success
```

When both options are omitted, the converter automatically removes the
unavailable prefix and validates the remaining timeline. With an explicit
range, sample availability and 30 Hz continuity are required inside the range;
bad rows outside it are recorded in `audit/excluded_rows.jsonl` instead of
blocking the reviewed segment. The derived metadata records the requested and
resolved absolute ranges, selected timestamps, selected sample count, and the
excluded prefix/suffix counts. The raw archive remains unchanged.

Without `--reviewed-success`, a materialized episode remains unlabeled and
cannot be exported for behavior cloning. Only add that flag after reviewing
a complete successful task demonstration, not an SDK diagnostic recording.
After reviewing the complete successful task, export the first training view:

```bash
PYTHONPATH=src python -m episode_dataset.cli export \
  data/dh_training_candidates/episode-UUID \
  act-hdf5 data/dh_training_candidates/episode-UUID.hdf5

PYTHONPATH=src python -m episode_dataset.cli export \
  data/dh_training_candidates/episode-UUID \
  lerobot-v3 data/dh_training_candidates/lerobot-episode-UUID \
  --repo-id local/jaka_dh_pick_place

PYTHONPATH=src python -m episode_dataset.cli smoke-lerobot-v3 \
  data/dh_training_candidates/lerobot-episode-UUID \
  --repo-id local/jaka_dh_pick_place \
  --state-dim 6 --action-dim 7
```

The LeRobot export writes both RGB streams, six measured arm values in
`observation.state`, and the DH target as action dimension seven. Its
`meta/embodied_lab_raw_provenance.json` records channel order, units, action
semantics, and explicitly that measured DH state is absent from observation.
The RH56-specific training configuration and checkpoints do not become
DH-compatible automatically.

After closing a live session, check its original videos and causal samples:

```bash
PYTHONPATH=src python -m episode_dataset.dh_validation \
  data/dh_episodes/session_YYYYMMDD_HHMMSS_PID > /tmp/dh-audit.json
cat /tmp/dh-audit.json
```

The audit decodes both videos and checks frame references, source gaps, finite
six-joint values, sample periods, measured-state age, and DH command timestamps.
Exit code 0 means raw alignment checks passed; 2 means a missing or invalid
archive or sample. Reports remain outside the immutable source session.
`training_ready` remains false until the episode passes materialization, deep
validation, demonstration review, and the selected exporter. A successful raw
audit alone does not certify a training dataset or authorize hardware motion.
